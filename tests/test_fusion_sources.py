"""Tests du branchement sources_tarifaires -> fusion de preuves (V3.10, §4).

Couvre les trois maillons du câblage :
1. `preuves_pour_fusion` : mapping poids_juridique -> confiance + rôle ;
2. `fuse(..., preuves_tarifaires=...)` : les preuves tarifaires deviennent des
   Evidence identifiables par `source='sources_tarifaires:*'`, sans jamais
   produire de confirmation (§29) ;
3. la chaîne complète `rechercher_preuves` -> `preuves_pour_fusion` -> `fuse`
   sur une base temporaire (nomenclature EUR-Lex + avis EBTI valides).
"""
from datetime import date

import pytest

from server.fusion.engine import fuse
from sources_tarifaires import import_sources
from sources_tarifaires.db import get_session, init_db, reset_engine
from sources_tarifaires.models import AvisClassement, Nomenclature, Source
from sources_tarifaires.service import preuves_pour_fusion, rechercher_preuves

# La base temporaire ne contient qu'un code : le moteur de recherche par
# désignation est remplacé (fixture de conftest.py) pour que la chaîne testée
# soit celle du câblage, pas celle du scoring.
pytestmark = pytest.mark.usefixtures('moteur_designation_sur_base')


VISION = {
    'objet': 'marteau',
    'marque': 'WEDO',
    'caption': "Un marteau en acier à manche en bois, marqué WEDO.",
    'categorie': 'outillage',
    'caracteristiques': ['manche en bois'],
    'texte_visible': ['WEDO'],
    'identification_confiance': .8,
}


@pytest.fixture()
def session_tarif(tmp_path, monkeypatch):
    """Base temporaire avec les sources de référence + une nomenclature et un BTI valides."""
    monkeypatch.setenv('RITA_SOURCES_DB_PATH', str(tmp_path / 'fusion_sources.sqlite'))
    reset_engine()
    init_db()
    s = get_session()
    import_sources.import_sources_defaut(s)
    s.add(Nomenclature(code='7323', libelle="Articles de ménage ou d'hygiène domestique en acier",
                       niveau='SH6', date_debut_application=date(2020, 1, 1),
                       date_fin_application=date(2027, 1, 1)))
    src_ebti = s.query(Source).filter_by(nom='EBTI').one()
    s.add(AvisClassement(
        type='BTI', numero='BTI-MARTEAU-1', description_produit='marteau en acier à manche',
        code_nomenclature='7323', est_actif=True, en_cache=True, source_id=src_ebti.id,
        date_emission=date(2023, 1, 1), date_expiration=date(2030, 1, 1),
    ))
    s.commit()
    yield s
    s.close()
    reset_engine()


# --- 1. Mapping poids juridique -> confiance et rôle -------------------------

def test_preuves_pour_fusion_mapping_poids_et_role():
    resultat = {
        'nomenclatures': [{'code': '7323', 'libelle': 'Articles en acier', 'source': 'EUR-Lex', 'poids_juridique': 1}],
        'textes_normatifs': [{'type': 'note de chapitre', 'reference_officielle': 'NC ch. 73, note 1',
                              'source': 'EUR-Lex', 'poids_juridique': 1}],
        'avis_classement': [{'numero': 'BTI-1', 'code_nomenclature': '7323', 'source': 'EBTI', 'poids_juridique': 3},
                            {'numero': 'WEB-1', 'code_nomenclature': '7323', 'source': 'web', 'poids_juridique': 6}],
    }
    preuves = preuves_pour_fusion(resultat)

    assert [p['field'] for p in preuves] == ['classement', 'texte_normatif', 'avis_classement', 'avis_classement']
    assert all(p['source'].startswith('sources_tarifaires:') for p in preuves)
    # poids 1 (contraignant) -> 0.90 et rôle support ; poids 3 -> 0.60 support
    assert preuves[0]['confidence'] == .90 and preuves[0]['role'] == 'support'
    assert preuves[2]['confidence'] == .60 and preuves[2]['role'] == 'support'
    # poids 6 (web, indicatif) -> 0.30 et rôle faible : elle informe, elle ne confirme pas
    assert preuves[3]['confidence'] == .30 and preuves[3]['role'] == 'faible'


def test_preuves_pour_fusion_resultat_vide():
    assert preuves_pour_fusion({'statut': 'aucun_resultat'}) == []


# --- 1 bis. La confiance dépend de la méthode, pas seulement de la source ----

def test_candidat_non_corrobore_reste_une_preuve_faible():
    # Code proposé par recouvrement de mots, aucun RTC ne le couvre : même une
    # source contraignante (EUR-Lex, poids 1) ne peut pas le donner à 0.90.
    preuves = preuves_pour_fusion({
        'nomenclatures': [{'code': '6912 00 83', 'libelle': 'Vaisselle en céramique',
                           'source': 'EUR-Lex', 'poids_juridique': 1}],
    })
    assert preuves[0]['field'] == 'classement'
    assert preuves[0]['confidence'] == .45
    assert preuves[0]['role'] == 'faible'


def test_candidat_corrobore_par_un_rtc_redevient_support():
    # Le même code, couvert par un RTC (EBTI, poids 3) : la preuve est étayée.
    preuves = preuves_pour_fusion({
        'nomenclatures': [{'code': '6912 00 83', 'libelle': 'Vaisselle en céramique',
                           'source': 'EUR-Lex', 'poids_juridique': 1}],
        'avis_classement': [{'numero': 'BTI-TASSE-1', 'code_nomenclature': '6912 00 83',
                             'source': 'EBTI', 'poids_juridique': 3}],
    })
    assert preuves[0]['confidence'] == .90 and preuves[0]['role'] == 'support'


def test_note_explicative_ne_corrobore_pas_un_code():
    # Une note documente la position et ses sous-positions : elle ne tranche pas
    # le classement de l'article, donc elle ne relève pas la confiance du code.
    preuves = preuves_pour_fusion({
        'nomenclatures': [{'code': '6912 00 83', 'libelle': 'Vaisselle en céramique',
                           'source': 'EUR-Lex', 'poids_juridique': 1}],
        'textes_normatifs': [{'type': 'note explicative', 'reference_officielle': 'NENC 52019XC0329(02)',
                              'codes': ['6912 00 83'], 'source': 'EUR-Lex', 'poids_juridique': 1}],
    })
    assert preuves[0]['confidence'] == .45 and preuves[0]['role'] == 'faible'
    assert preuves[1]['confidence'] == .90 and preuves[1]['role'] == 'support'


def test_avis_retenu_par_sa_description_reste_faible():
    # RTC rattaché à un autre code que le candidat : il a été retenu parce que
    # sa description recoupe l'analyse, il ne corrobore pas le code proposé.
    preuves = preuves_pour_fusion({
        'nomenclatures': [{'code': '6912 00 83', 'libelle': 'Vaisselle en céramique',
                           'source': 'EUR-Lex', 'poids_juridique': 1}],
        'avis_classement': [{'numero': 'BTI-CARTON', 'code_nomenclature': '4823 69 10',
                             'source': 'EBTI', 'poids_juridique': 3}],
    })
    avis = [p for p in preuves if p['field'] == 'avis_classement'][0]
    assert avis['confidence'] == .45 and avis['role'] == 'faible'
    assert preuves[0]['confidence'] == .45 and preuves[0]['role'] == 'faible'


# --- 2. fuse() consomme les preuves tarifaires ------------------------------

def test_fuse_ajoute_les_evidences_tarifaires():
    preuves = preuves_pour_fusion({
        'nomenclatures': [{'code': '7323', 'libelle': 'Articles en acier', 'source': 'EUR-Lex', 'poids_juridique': 1}],
    })
    resultat = fuse(VISION, [], {'version': 'test'}, [], preuves_tarifaires=preuves)
    tarifaires = [e for e in resultat.preuves if e.source.startswith('sources_tarifaires:')]

    assert len(tarifaires) == 1
    assert tarifaires[0].source == 'sources_tarifaires:EUR-Lex'
    assert tarifaires[0].field == 'classement'
    assert tarifaires[0].value.startswith('7323')
    # Code proposé par recouvrement de mots, non corroboré : preuve faible,
    # la fusion la transporte sans la transformer en support.
    assert tarifaires[0].confidence == .45
    assert tarifaires[0].role == 'faible'
    # §29 : une preuve tarifaire reste une preuve, jamais une confirmation
    assert all(e.role != 'confirme' for e in resultat.preuves)


def test_fuse_sans_preuves_tarifaires_aucune_evidence():
    resultat = fuse(VISION, [], {'version': 'test'})
    assert not [e for e in resultat.preuves if e.source.startswith('sources_tarifaires:')]


# --- 3. Chaîne complète base -> preuves -> fusion ---------------------------

def test_chaine_complete_recherche_preuves_vers_fusion(session_tarif):
    tarif = rechercher_preuves('marteau', "Un marteau en acier à manche en bois.", '2024-06-01')
    assert [n['code'] for n in tarif['nomenclatures']] == ['7323']
    assert [a['numero'] for a in tarif['avis_classement']] == ['BTI-MARTEAU-1']

    preuves = preuves_pour_fusion(tarif)
    resultat = fuse(VISION, [], {'version': 'test'}, [], preuves_tarifaires=preuves)
    valeurs = [e.value for e in resultat.preuves if e.source.startswith('sources_tarifaires:')]
    assert any(v.startswith('7323') for v in valeurs)
    assert any(v.startswith('BTI-MARTEAU-1') for v in valeurs)


def test_chaine_complete_date_hors_validite_exclut_tout(session_tarif):
    # Nomenclature valable jusqu'au 2027-01-01 et BTI jusqu'au 2030-01-01 : à une
    # date postérieure, le filtre de validité centralisé doit tout exclure.
    tarif = rechercher_preuves('marteau', "Un marteau en acier à manche en bois.", '2031-06-01')
    assert tarif['avis_classement'] == []
    assert tarif['nomenclatures'] == []
    assert preuves_pour_fusion(tarif) == []
