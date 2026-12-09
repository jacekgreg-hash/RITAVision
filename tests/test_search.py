"""Tests de la recherche par désignation (nomenclature TARIC officielle) — V3.4.

La nomenclature data/tariff/nomenclature_fr.json est générée par
tools/import_taric.py et versionnée ; les positions ci-dessous sont celles de
la référence 2026-10.
"""

import pytest

from pathlib import Path

from server.tariff.search import CONFIANCE_MAX, NOMENCLATURE_PATH, rechercher

pytestmark = pytest.mark.skipif(
    not Path(NOMENCLATURE_PATH).exists(),
    reason='nomenclature absente — lancer python tools/import_taric.py')


def test_recherche_perceuse():
    r = rechercher(['perceuse électrique', 'perceuse noire avec mandrin', '', 'BLACK+DECKER'])
    assert r['statut'] == 'candidats'
    assert r['candidats'][0]['code'].startswith('8467')   # outils à main, perceuses
    assert any('perceuse' in raison for c in r['candidats'] for raison in c['raisons'])


def test_recherche_velo_synonyme():
    # « vélo » (et « bike ») -> « bicyclettes » ; la position 8712 doit
    # domancer les pièces qui la mentionnent (pneus 4011, chambres à air 4013).
    r = rechercher(['vélo', 'vélo de course bleu', '', 'RACING BIKE'])
    codes = [c['code'] for c in r['candidats']]
    assert codes[0].startswith('8712')                    # bicyclettes elles-mêmes
    assert not codes[0].startswith('4011')                # pas des pneumatiques en tête


def test_recherche_casque_audio_pas_viande():
    # La viande ovine « en casque ou demi-casque » (0204) doit céder devant la
    # position 8518 (casques) grâce au bonus de position tarifaire.
    r = rechercher(['casque audio', 'casque circum-aural noir', '', 'SONY WH-1000'])
    assert r['candidats'][0]['code'].startswith('8518')


def test_recherche_aspirateur():
    r = rechercher(['aspirateur', 'aspirateur traîneau rouge', '', 'PHILIPS'])
    assert r['candidats'][0]['code'].startswith('8508')


def test_recherche_sac():
    r = rechercher(['sac à dos', 'sac tissu noir', '', 'BACKPACK'])
    assert r['candidats'][0]['code'].startswith('4202')


def test_recherche_bouilloire_via_notes_explicatives():
    # « bouilloire » n'existe dans aucune désignation CN, mais les notes
    # explicatives officielles disent que relèvent de 8516 10 11/80
    # « les chaudières électriques qui produisent uniquement de l'eau chaude ».
    # « électrique » (légende réaliste) départage des mentions de contexte
    # (« tubes POUR les centrales électriques » 7304, chaudières à vapeur 8402).
    r = rechercher(['bouilloire', 'bouilloire électrique en acier inoxydable', '', 'PHILIPS'])
    assert r['statut'] == 'candidats'
    assert r['source'] == 'notes_explicatives'
    codes = [c['code'] for c in r['candidats']]
    assert codes[0].startswith('8516 10')            # chauffe-eau : la bouilloire
    assert not codes[0].startswith('7304')           # pas des tubes d'acier
    raison = r['candidats'][0]['raisons'][0]
    assert 'note explicative' in raison
    assert "chaudières électriques" in raison       # citation du texte officiel


def test_moteur_bouilloire_via_notes():
    from server.tariff.engine import propose_classement
    r = propose_classement({'objet': 'bouilloire', 'caracteristiques': ['inox']},
                           'bouilloire électrique en acier inoxydable', [])
    assert r['statut'] == 'candidats_a_departager'
    assert r['recherche'] == 'notes_explicatives'
    assert r['candidats'][0]['code'].startswith('8516 10')
    assert r['questions'] and r['questions'][0]['champ'] == 'nature'


def test_recherche_nature_illisible_refuse():
    # Une nature absente de la nomenclature ET des notes explicatives ne
    # produit rien — la matière seule ne classe pas.
    r = rechercher(['flibustier', 'flibustier en acier inoxydable', '', 'PHILIPS'])
    assert r['statut'] == 'aucun_resultat'
    assert r['candidats'] == []
    assert 'nature non trouvée' in r['raison']


def test_recherche_sans_texte():
    r = rechercher(['', '', ''])
    assert r['statut'] == 'aucun_resultat'
    assert r['candidats'] == []


def test_recherche_preuve_faible_ne_confirme_jamais():
    r = rechercher(['aspirateur', 'aspirateur', '', ''])
    for c in r['candidats']:
        assert c['statut'] == 'propose'
        assert c['confiance'] <= CONFIANCE_MAX


# --- intégration au moteur tarifaire (repli hors familles codées) ---

def test_moteur_hors_familles_propose_via_designation():
    from server.tariff.engine import propose_classement
    # « bouilloire » : pas de mapping direct ni de famille codée -> branche
    # recherche par désignation dans la nomenclature officielle (§9).
    r = propose_classement({'objet': 'bouilloire', 'caracteristiques': ['noir', 'électrique']},
                           'bouilloire électrique sur un plan de travail', [])
    assert r['statut'] == 'candidats_a_departager'
    assert r['recherche'] in ('designation', 'notes_explicatives')  # les 2 branches = recherche faible §9
    assert r['candidats'] and r['candidats'][0]['code'].startswith('8516')
    assert r['questions'] and r['questions'][0]['champ'] == 'nature'


def test_moteur_nature_inconnue_sans_texte_reste_impossible():
    from server.tariff.engine import propose_classement
    r = propose_classement({'objet': None}, '', [])
    assert r['statut'] == 'impossible'
    assert r['candidats'] == []


def test_recherche_tasse_ceramique_visée_6912():
    # Régression test mobile V3.9.4 : la légende « tasse en céramique de
    # couleur principale blanche... » partait en 3207 (couleurs préparées)
    # à cause du mot « couleur » ; la bonne position est 6912 (vaisselle).
    from server.tariff.engine import propose_classement
    r = propose_classement(
        {'objet': None},
        'Cette marchandise est une tasse en céramique de couleur principale blanche '
        'avec une base et un rebord intérieur teintés en rose pâle, sans logo.',
        [])
    assert r['candidats']
    assert r['candidats'][0]['code'].startswith('6912')
    assert not r['candidats'][0]['code'].startswith('3207')


def test_recherche_cuillere_inox_visée_8215():
    # Régression test mobile V3.9.4 : « cuillère en acier inoxydable » partait
    # en 7218 (lingots d'aciers inoxydables) ; la bonne position est 8215.
    from server.tariff.engine import propose_classement
    r = propose_classement(
        {'objet': None},
        'cuillère en métal, probablement en acier inoxydable, de forme ovale, '
        'surface lisse, destinée à un usage culinaire',
        [])
    assert r['candidats']
    assert r['candidats'][0]['code'].startswith('8215')
    assert not r['candidats'][0]['code'].startswith('7218')


def test_audit_marchandises_nom_tete_et_gate_chapitre():
    # Régression audit V3.9.5 : nom-tête + gate chapitre + matières pénalisées.
    from server.tariff.engine import propose_classement
    cas = [
        ('casserole en acier inoxydable avec couvercle', '7323'),
        ('jean en denim coupe droite', '6203'),
        ('portefeuille en cuir avec compartiments', '4202'),
        ('parapluie pliant en nylon avec manche en bois', '6601'),
        ('chargeur de téléphone mural avec prise USB', '8504'),
        ('savon solide en boîte', '3401'),
        ('t-shirt en coton manches courtes', '6109'),
        ('casque audio sans fil réduction de bruit', '8518'),
    ]
    for caption, attendu in cas:
        r = propose_classement({'objet': None}, caption, [])
        assert r['candidats'], caption
        top = r['candidats'][0]['code'].replace(' ', '')
        assert top.startswith(attendu), f'{caption!r} -> {top} au lieu de {attendu}'


def test_banc_ambiguites_semantiques_phase3():
    # Banc ambiguïtés (phase 3, embeddings) : cas résolus et verrouillés.
    # Les cas encore KO (bouteille plastique, souris, poêle, montre connectée...)
    # restent des « candidats à départager » avec question §31.3 — jamais une
    # fausse confirmation.
    from server.tariff.engine import propose_classement
    cas = [
        ('bouteille en verre vert pour vin, avec bouchon liège', '7010'),
        ('lunettes de soleil avec verres teintés noires', '9003'),
        ('ampoule LED vissable culot E27 pour lampe de salon', '8539'),
    ]
    for caption, attendu in cas:
        r = propose_classement({'objet': None}, caption, [])
        assert r['candidats'], caption
        assert r['candidats'][0]['code'].replace(' ', '').startswith(attendu), caption
    # Cas ambigu : le moteur ne tranche pas seul -> question posée, statut faible
    r = propose_classement({'objet': None}, 'bouteille en plastique transparent avec bouchon vissable', [])
    assert r['statut'] in ('candidats_a_departager', 'impossible')


def test_marque_fuzzy_ocr_et_non_faux_positif():
    # V3.9.7 : fuzzy Levenshtein sur l'OCR bruité (marques sûres uniquement)
    from server.utils.brands import find_brand_fuzzy
    assert find_brand_fuzzy('NIIKE P-6000 sur languette') == 'Nike'
    assert find_brand_fuzzy('LISSE 2024') is None  # pas de faux positif
    assert find_brand_fuzzy('BOCH') is None       # token trop court


def test_modele_extrait_par_regex_sur_ocr():
    # V3.9.7 : la référence produit lue par OCR alimente modele_candidate (faible)
    from server.vision.enrich import enrich_vision
    fast = {'caption': 'chaussure de sport noire', 'marque': None}
    enrich_vision(fast, ['NIKE', 'P-6000', 'ref CN0149-001'])
    assert fast['marque'] == 'Nike'
    assert fast.get('modele_candidate') == 'P-6000'


def test_code_taric_catalogue_propage_si_candidat_fort():
    # V3.9.7 : chaînage identification -> classement via code_taric du catalogue
    from server.candidates.merge import apply_candidate_decision_to_produit
    from server.tariff.engine import propose_classement
    produit = {}
    decision = {'statut': 'candidat_fort', 'candidat': 'candidate:nike:p6000', 'confiance': 0.9}
    cands = [{'id': 'candidate:nike:p6000', 'modele': 'P-6000', 'code_taric': '6403 51 00'}]
    apply_candidate_decision_to_produit(produit, decision, cands)
    assert produit.get('code_taric_suggere') == '6403 51 00'
    r = propose_classement(produit, 'chaussure de sport Nike P-6000', [])
    assert r['candidats'] and r['candidats'][0]['code'].replace(' ', '').startswith('640351')
