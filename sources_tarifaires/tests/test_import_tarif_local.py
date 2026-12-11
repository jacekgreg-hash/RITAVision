"""Tests de la conversion de l'extraction TARIC locale (hors ligne).

Couvre : niveaux et hiérarchie de la nomenclature, création des positions (SH4)
sans doublon, liaisons des notes explicatives (listes et plages de codes),
rattachement des RTC masqués par cascade, et déduplication des mesures TARIC
(une mesure contradictoire n'est jamais arbitrée). L'idempotence est vérifiée
sur un second import complet.
"""
import json
import sqlite3
from datetime import date
from pathlib import Path

import pytest

from sources_tarifaires import import_sources, import_tarif_local
from sources_tarifaires.db import get_session, init_db, reset_engine
from sources_tarifaires.models import (
    AvisClassement, MesureTaric, Nomenclature, TexteNormatif,
)


@pytest.fixture()
def session(tmp_path, monkeypatch):
    monkeypatch.setenv('RITA_SOURCES_DB_PATH', str(tmp_path / 'test_sources.sqlite'))
    reset_engine()
    init_db()
    s = get_session()
    import_sources.import_sources_defaut(s)
    yield s
    s.close()
    reset_engine()


def _ecrire_nomenclature(dossier: Path, codes: list[dict]) -> Path:
    chemin = dossier / 'nomenclature_fr.json'
    chemin.write_text(json.dumps({'version': 'TARIC test', 'codes': codes}, ensure_ascii=False),
                      encoding='utf-8')
    return chemin


def _ecrire_notes(dossier: Path, segments: list[dict]) -> Path:
    chemin = dossier / 'notes_cn_fr.json'
    chemin.write_text(json.dumps({
        'reference': 'TEXTE consolidé: 52019XC0329(02) — FR — 31.10.2019',
        'segments': segments,
    }, ensure_ascii=False), encoding='utf-8')
    return chemin


def _ecrire_rti(dossier: Path, lignes: list[tuple]) -> Path:
    chemin = dossier / 'ebti.sqlite'
    con = sqlite3.connect(chemin)
    con.execute('CREATE TABLE rti (ref TEXT, pays TEXT, debut TEXT, fin TEXT, '
                'mask10 TEXT, prefix TEXT, description TEXT)')
    con.executemany('INSERT INTO rti VALUES (?, ?, ?, ?, ?, ?, ?)', lignes)
    con.commit()
    con.close()
    return chemin


def _ecrire_mesures(dossier: Path, lignes: list[tuple]) -> Path:
    chemin = dossier / 'fiscal.sqlite'
    con = sqlite3.connect(chemin)
    con.execute('CREATE TABLE mesures (code10 TEXT, geo TEXT, geo_nom TEXT, type TEXT, '
                'type_nom TEXT, taux REAL, brut TEXT, legal TEXT, add_code TEXT, '
                'order_no TEXT, debut TEXT, fin TEXT)')
    con.executemany(
        'INSERT INTO mesures VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        [(c, g, 'ERGA OMNES', t, 'Third country duty', taux, '', '', '', '', debut, fin)
         for c, g, t, taux, debut, fin in lignes],
    )
    con.commit()
    con.close()
    return chemin


# --- Nomenclature -------------------------------------------------------------

def test_nomenclature_niveaux_positions_et_parents(session, tmp_path):
    """Niveaux traduits, position SH4 créée depuis `position`, parents reliés."""
    fichier = _ecrire_nomenclature(tmp_path, [
        {'code': '3207 10 00', 'niveau': 6, 'designation': 'Pigments, pigments à base de dioxyde de titane',
         'position': 'Pigments, opacifiants et couleurs préparés'},
        {'code': '3207 10 00 10', 'niveau': 10, 'designation': 'Pigments, autres',
         'position': 'Pigments, opacifiants et couleurs préparés'},
    ])
    resultat = import_tarif_local.importer_nomenclature(session, fichier)

    assert resultat['nomenclatures'] == 2
    assert resultat['positions'] == 1     # la position 3207 n'est pas déclarable
    assert resultat['parents'] == 2       # SH6 -> SH4, TARIC10 -> SH6

    position = session.get(Nomenclature, '3207 00 00')
    assert position is not None and position.niveau == 'SH4'
    assert position.libelle == 'Pigments, opacifiants et couleurs préparés'
    assert position.code_parent is None
    sh6 = session.get(Nomenclature, '3207 10 00')
    assert sh6.niveau == 'SH6' and sh6.code_parent == '3207 00 00'
    taric = session.get(Nomenclature, '3207 10 00 10')
    assert taric.niveau == 'TARIC10' and taric.code_parent == '3207 10 00'


def test_position_deja_declaree_non_dupliquee(session, tmp_path):
    """Une position déclarable telle quelle ne reçoit pas de doublon SH4."""
    fichier = _ecrire_nomenclature(tmp_path, [
        {'code': '4417 00 00', 'niveau': 6, 'designation': 'Outils et manches à outils',
         'position': 'Outils, montures et manches d’outils'},
    ])
    resultat = import_tarif_local.importer_nomenclature(session, fichier)

    assert resultat['positions'] == 0
    assert session.query(Nomenclature).count() == 1
    assert session.get(Nomenclature, '4417 00 00').niveau == 'SH6'


# --- Notes explicatives (NENC) ------------------------------------------------

def test_notes_listes_plages_et_prefixes(session, tmp_path):
    """Liste, plage de codes et préfixe de position sont tous reliés."""
    _ecrire_nomenclature(tmp_path, [
        {'code': '0101 21 00', 'niveau': 6, 'designation': 'Chevaux reproducteurs', 'position': 'Chevaux vivants'},
        {'code': '0101 29 10', 'niveau': 8, 'designation': 'Chevaux de boucherie', 'position': 'Chevaux vivants'},
        {'code': '0101 29 90', 'niveau': 8, 'designation': 'Chevaux autres', 'position': 'Chevaux vivants'},
        {'code': '0102 21 10', 'niveau': 8, 'designation': 'Bovins reproducteurs', 'position': 'Bovins vivants'},
        {'code': '0102 29 99', 'niveau': 8, 'designation': 'Bovins autres', 'position': 'Bovins vivants'},
        {'code': '0102 31 00', 'niveau': 6, 'designation': 'Bovins sauvages', 'position': 'Bovins vivants'},
    ])
    import_tarif_local.importer_nomenclature(session, tmp_path / 'nomenclature_fr.json')
    fichier = _ecrire_notes(tmp_path, [
        {'codes': '0101 29 10 et 0101 29 90', 'texte': 'Ne relèvent pas de cette sous-position...'},
        {'codes': '0102 21 10 à 0102 29 99', 'texte': 'Plage de sous-positions bovines.'},
        {'codes': '0101', 'texte': 'Note de position sur les chevaux vivants.'},
        {'codes': '9999', 'texte': 'Code absent de la nomenclature.'},
    ])
    resultat = import_tarif_local.importer_notes(session, fichier)

    assert resultat['textes'] == 3
    assert resultat['notes_non_liees'] == 1        # 9999 : aucun code correspondant
    liste = session.query(TexteNormatif).filter_by(contenu='Ne relèvent pas de cette sous-position...').one()
    assert sorted(n.code for n in liste.nomenclatures) == ['0101 29 10', '0101 29 90']
    plage = session.query(TexteNormatif).filter_by(contenu='Plage de sous-positions bovines.').one()
    assert sorted(n.code for n in plage.nomenclatures) == ['0102 21 10', '0102 29 99']
    position = session.query(TexteNormatif).filter_by(contenu='Note de position sur les chevaux vivants.').one()
    # Préfixe 0101 : la position créée et toutes ses sous-positions couvertes.
    assert sorted(n.code for n in position.nomenclatures) == ['0101 00 00', '0101 21 00', '0101 29 10', '0101 29 90']
    assert liste.type == 'note explicative'
    assert liste.reference_officielle == 'NENC 52019XC0329(02)'
    assert liste.date_debut_application == date(2019, 10, 31)


# --- RTC / EBTI ---------------------------------------------------------------

def test_rti_rattache_le_code_par_cascade(session, tmp_path):
    """Un RTC masqué est rattaché au code le plus spécifique réellement déclaré."""
    _ecrire_nomenclature(tmp_path, [
        {'code': '6403 51 00', 'niveau': 6, 'designation': 'Chaussures de sport', 'position': 'Chaussures'},
    ])
    import_tarif_local.importer_nomenclature(session, tmp_path / 'nomenclature_fr.json')
    fichier = _ecrire_rti(tmp_path, [
        ('BTI-EXACT', 'FR', '01/02/2024', '01/02/2027', '6403510000', '6403510000',
         'Chaussure de sport en cuir'),
        ('BTI-MASQUE', 'FR', '01/02/2024', '01/02/2027', '6403*', '6403',
         'Chaussure à dessus en cuir'),
        ('BTI-EXPIRE', 'FR', '01/02/2019', '01/02/2022', '6403510000', '6403510000',
         'Chaussure ancienne'),
    ])
    resultat = import_tarif_local.importer_rti(session, fichier, aujourdhui=date(2026, 1, 1))

    assert resultat['avis'] == 3
    assert resultat['sans_code'] == 1          # masque « 6403* » : aucune position certaine
    exact = session.query(AvisClassement).filter_by(numero='BTI-EXACT').one()
    assert exact.code_nomenclature == '6403 51 00'
    assert exact.date_emission == date(2024, 2, 1)
    assert exact.date_expiration == date(2027, 2, 1)
    assert exact.est_actif is True
    assert exact.en_cache is False             # base publique, pas l'API EBTI
    assert exact.source.nom == 'EBTI'
    expire = session.query(AvisClassement).filter_by(numero='BTI-EXPIRE').one()
    assert expire.est_actif is False


# --- Mesures TARIC ------------------------------------------------------------

def test_mesures_erga_omnes_dedupliquees_et_contradictoires_ignorees(session, tmp_path):
    """Deux mesures au même niveau qui se contredisent ne sont pas arbitrées."""
    _ecrire_nomenclature(tmp_path, [
        {'code': '6403 51 00', 'niveau': 6, 'designation': 'Chaussures de sport', 'position': 'Chaussures'},
    ])
    import_tarif_local.importer_nomenclature(session, tmp_path / 'nomenclature_fr.json')
    fichier = _ecrire_mesures(tmp_path, [
        # même code CN8, même date, même taux -> une seule mesure
        ('6403510010', '1011', '103', 0.08, '01-01-2020', ''),
        ('6403510020', '1011', '103', 0.08, '01-01-2020', ''),
        # même code, même date, taux différents -> écartées
        ('6403510030', '1011', '103', 0.12, '01-01-2021', ''),
        ('6403510040', '1011', '103', 0.04, '01-01-2021', ''),
        # origine hors ERGA OMNES -> non importée
        ('6403510010', 'CN', '103', 0.20, '01-01-2020', ''),
        # code absent de la nomenclature -> non importé
        ('9999999999', '1011', '103', 0.05, '01-01-2020', ''),
    ])
    resultat = import_tarif_local.importer_mesures(session, fichier)

    assert resultat['mesures'] == 1
    assert resultat['contradictoires'] == 1
    assert resultat['sans_code'] == 1
    mesure = session.query(MesureTaric).one()
    assert mesure.code_nomenclature == '6403 51 00'
    assert mesure.type_mesure == '103'
    assert mesure.taux == pytest.approx(0.08)
    assert mesure.date_debut == date(2020, 1, 1)
    assert mesure.date_fin is None


# --- Orchestration ------------------------------------------------------------

def test_import_complet_idempotent(session, tmp_path):
    """Rejouer l'import ne crée aucun doublon."""
    _ecrire_nomenclature(tmp_path, [
        {'code': '6403 51 00', 'niveau': 6, 'designation': 'Chaussures de sport', 'position': 'Chaussures'},
    ])
    _ecrire_notes(tmp_path, [{'codes': '6403', 'texte': 'Note de position sur les chaussures.'}])
    _ecrire_rti(tmp_path, [('BTI-1', 'FR', '01/02/2024', '01/02/2027', '6403510000', '6403510000',
                            'Chaussure de sport')])
    _ecrire_mesures(tmp_path, [('6403510010', '1011', '103', 0.08, '01-01-2020', '')])

    premier = import_tarif_local.importer_depuis_tarif(session, tmp_path)
    second = import_tarif_local.importer_depuis_tarif(session, tmp_path)

    assert premier['nomenclature']['nomenclatures'] == 1
    assert second['nomenclature']['nomenclatures'] == 0
    assert second['notes']['textes'] == 0
    assert second['rti']['avis'] == 0
    assert second['mesures']['mesures'] == 0
    assert session.query(Nomenclature).count() == 2      # le code + sa position
    assert session.query(TexteNormatif).count() == 1
    assert session.query(AvisClassement).count() == 1
    assert session.query(MesureTaric).count() == 1
    # Seconde exécution : les liaisons notes <-> codes ne se dupliquent pas non plus.
    note = session.query(TexteNormatif).one()
    assert [n.code for n in note.nomenclatures] == ['6403 00 00', '6403 51 00']
