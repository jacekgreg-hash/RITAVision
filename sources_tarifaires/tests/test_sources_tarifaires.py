"""Tests de la couche sources_tarifaires.

Couvre : filtre de validité temporelle (BTI expiré / nomenclature périmée
exclus), hiérarchie parent-enfant de la nomenclature, idempotence des imports,
et contrat JSON du service rechercher_preuves.
"""
import json
from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from sources_tarifaires import import_sources
from sources_tarifaires.db import init_db, reset_engine
from sources_tarifaires.models import (
    AvisClassement, Base, MesureTaric, Nomenclature, Source, TexteNormatif,
    textes_normatifs_nomenclature,
)
from sources_tarifaires.service import rechercher_preuves
from sources_tarifaires.validite import filtre_validite, parse_date

# Ces tests tournent sur une base temporaire : le moteur de recherche par
# désignation est remplacé (fixture de conftest.py) pour ne pas dépendre de
# l'index TARIC réel ni de la qualité du scoring, qui ont leurs propres bancs.
pytestmark = pytest.mark.usefixtures('moteur_designation_sur_base')


@pytest.fixture()
def session(tmp_path, monkeypatch):
    """Base SQLite temporaire + sources de référence seedées."""
    monkeypatch.setenv('RITA_SOURCES_DB_PATH', str(tmp_path / 'test_sources.sqlite'))
    reset_engine()
    init_db()
    from sources_tarifaires.db import get_session
    s = get_session()
    import_sources.import_sources_defaut(s)
    yield s
    s.close()
    reset_engine()


def _seed_nomenclature_hierarchie(s):
    """SH2 '64' -> SH6 '6403' -> NC8 '6403 51' : hiérarchie parent-enfant."""
    s.add(Nomenclature(code='64', libelle='Chaussures, guêtres et articles similaires', niveau='SH2',
                        date_debut_application=date(2020, 1, 1)))
    s.add(Nomenclature(code='6403', libelle='Chaussures à dessus en cuir', niveau='SH6', code_parent='64',
                        date_debut_application=date(2020, 1, 1)))
    s.add(Nomenclature(code='6403 51', libelle='Chaussures de sport à dessus en cuir', niveau='NC8',
                        code_parent='6403', date_debut_application=date(2020, 1, 1)))
    s.commit()


# --- 2. Filtre de validité temporelle (fonction unique centralisée) ---

def test_bti_expire_exclu_bti_actif_inclus(session):
    src_ebti = session.query(Source).filter_by(nom='EBTI').one()
    session.add(AvisClassement(
        type='BTI', numero='BTI-EXPIRE', description_produit='chaussure de sport',
        code_nomenclature='6403 51', est_actif=True, en_cache=True, source_id=src_ebti.id,
        date_emission=date(2019, 1, 1), date_expiration=date(2021, 12, 31),
    ))
    session.add(AvisClassement(
        type='BTI', numero='BTI-ACTIF', description_produit='chaussure de sport',
        code_nomenclature='6403 51', est_actif=True, en_cache=True, source_id=src_ebti.id,
        date_emission=date(2022, 1, 1), date_expiration=date(2030, 12, 31),
    ))
    session.commit()

    q = filtre_validite(
        session.query(AvisClassement), date(2024, 6, 1),
        AvisClassement.date_emission, AvisClassement.date_expiration,
    )
    numeros = {a.numero for a in q.all()}
    assert 'BTI-ACTIF' in numeros
    assert 'BTI-EXPIRE' not in numeros  # expiré -> exclu


def test_nomenclature_perimee_exclue(session):
    session.add(Nomenclature(code='9999', libelle='Ancienne nomenclature périmée', niveau='SH2',
                             date_debut_application=date(2015, 1, 1), date_fin_application=date(2020, 12, 31)))
    session.add(Nomenclature(code='6403', libelle='Chaussures', niveau='SH6',
                             date_debut_application=date(2021, 1, 1)))
    session.commit()

    q = filtre_validite(
        session.query(Nomenclature), date(2024, 6, 1),
        Nomenclature.date_debut_application, Nomenclature.date_fin_application,
    )
    codes = {n.code for n in q.all()}
    assert '6403' in codes
    assert '9999' not in codes  # périmée -> exclue


def test_filtre_accepte_date_iso(session):
    session.add(Nomenclature(code='6403', libelle='Chaussures', niveau='SH6',
                             date_debut_application=date(2021, 1, 1)))
    session.commit()
    q = filtre_validite(session.query(Nomenclature), '2024-06-01',
                        Nomenclature.date_debut_application, Nomenclature.date_fin_application)
    assert [n.code for n in q.all()] == ['6403']
    assert parse_date('2024-06-01') == date(2024, 6, 1)


# --- Hiérarchie parent-enfant de la nomenclature ---

def test_hierarchie_parent_enfant(session):
    _seed_nomenclature_hierarchie(session)
    nc8 = session.get(Nomenclature, '6403 51')
    assert nc8.parent.code == '6403'
    assert nc8.parent.parent.code == '64'
    sh2 = session.get(Nomenclature, '64')
    assert {e.code for e in sh2.enfants} == {'6403'}


# --- 3. Idempotence des imports ---

def _fichier_json(tmp_path, nom, contenu) -> str:
    p = tmp_path / nom
    p.write_text(json.dumps(contenu), encoding='utf-8')
    return str(p)


def test_import_nomenclature_idempotent(session, tmp_path):
    f = _fichier_json(tmp_path, 'nomenc.json', [
        {'code': '6403', 'libelle': 'Chaussures à dessus en cuir', 'niveau': 'SH6',
         'code_parent': '64', 'date_debut_application': '2020-01-01'},
    ])
    n1 = import_sources.import_nomenclature(session, f)
    n2 = import_sources.import_nomenclature(session, f)  # réexécution
    assert n1 == 1
    assert n2 == 0
    assert session.query(Nomenclature).count() == 1
    # mise à jour du libellé sans doublon
    f2 = _fichier_json(tmp_path, 'nomenc2.json', [
        {'code': '6403', 'libelle': 'Chaussures (libellé révisé)', 'niveau': 'SH6', 'code_parent': '64'},
    ])
    assert import_sources.import_nomenclature(session, f2) == 0
    assert session.query(Nomenclature).count() == 1
    assert session.get(Nomenclature, '6403').libelle == 'Chaussures (libellé révisé)'


def test_import_taric_idempotent(session, tmp_path):
    f = _fichier_json(tmp_path, 'taric.json', [
        {'code_nomenclature': '6403', 'type_mesure': 'droit_pays_tiers', 'taux': 0.08,
         'date_debut': '2024-01-01'},
    ])
    assert import_sources.import_taric(session, f) == 1
    assert import_sources.import_taric(session, f) == 0
    assert session.query(MesureTaric).count() == 1


def test_import_ebti_idempotent(session, tmp_path):
    f = _fichier_json(tmp_path, 'ebti.json', [
        {'type': 'BTI', 'numero': 'BTI-001', 'description_produit': 'chaussure de sport Nike',
         'code_nomenclature': '6403 51', 'date_emission': '2023-01-01',
         'date_expiration': '2028-01-01', 'est_actif': True},
    ])
    assert import_sources.import_ebti_fichier(session, f) == 1
    assert import_sources.import_ebti_fichier(session, f) == 0
    avis = session.query(AvisClassement).all()
    assert len(avis) == 1
    assert avis[0].en_cache is True


# --- 4. Service : rechercher_preuves (contrat JSON + poids juridique) ---

def test_rechercher_preuves_contrat_json(session):
    _seed_nomenclature_hierarchie(session)
    src_ebti = session.query(Source).filter_by(nom='EBTI').one()
    src_eurlex = session.query(Source).filter_by(nom='EUR-Lex').one()
    texte = TexteNormatif(
        type='note de chapitre', contenu='Note 4 du chapitre 64 : sont considérés comme articles de sport...',
        reference_officielle='Règlement (UE) 2021/1234, note de chapitre 64',
        source_id=src_eurlex.id, date_debut_application=date(2020, 1, 1),
    )
    texte.nomenclatures.append(session.get(Nomenclature, '6403'))
    session.add(texte)
    session.add(AvisClassement(
        type='BTI', numero='BTI-NIKE', description_produit='Chaussure de sport en cuir, modèle P-6000',
        code_nomenclature='6403 51', justification='Semelle extérieure en caoutchouc, usage sportif',
        est_actif=True, en_cache=True, source_id=src_ebti.id,
        date_emission=date(2023, 1, 1), date_expiration=date(2028, 1, 1),
    ))
    session.commit()

    res = rechercher_preuves('chaussure de sport', 'Nike P-6000 cuir semelle caoutchouc', '2024-06-01', session=session)

    # Contrat JSON consommable par la fusion de preuves
    json.dumps(res)
    assert res['date_operation'] == '2024-06-01'
    # nomenclatures candidates avec poids juridique + source
    assert res['nomenclatures'], 'au moins une nomenclature candidate'
    for n in res['nomenclatures']:
        assert isinstance(n['poids_juridique'], int) and 1 <= n['poids_juridique'] <= 6
        assert n['source'] in ('TARIC', 'EUR-Lex', 'EBTI', 'web')
    assert any(n['code'] == '6403' for n in res['nomenclatures'])
    # texte normatif lié au code retenu
    assert any('chapitre 64' in t['reference_officielle'] for t in res['textes_normatifs'])
    assert res['textes_normatifs'][0]['poids_juridique'] == 1
    # avis BTI pertinent (code 6403 51 dans les codes retenus via la hiérarchie)
    assert any(a['numero'] == 'BTI-NIKE' for a in res['avis_classement'])
    assert res['avis_classement'][0]['poids_juridique'] == 3


def test_rechercher_preuves_exclut_avis_expire(session):
    _seed_nomenclature_hierarchie(session)
    src_ebti = session.query(Source).filter_by(nom='EBTI').one()
    session.add(AvisClassement(
        type='BTI', numero='BTI-VIEUX', description_produit='chaussure de sport cuir',
        code_nomenclature='6403 51', est_actif=True, en_cache=True, source_id=src_ebti.id,
        date_emission=date(2018, 1, 1), date_expiration=date(2020, 12, 31),
    ))
    session.commit()
    res = rechercher_preuves('chaussure de sport', 'cuir', '2024-06-01', session=session)
    assert all(a['numero'] != 'BTI-VIEUX' for a in res['avis_classement'])
