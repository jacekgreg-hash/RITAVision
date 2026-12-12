"""Tests du garde-fou de profondeur et du classement dans un champ délimité.

Mesuré au banc de 20 photos réelles (V3.10.12) : le moteur ne se trompait pas
sur la nature des objets, il descendait trop profond, jusqu'aux clauses que la
photo ne porte pas — « Skis de fond » pour un ballon, « du Sri Lanka ou de la
Tunisie » pour un vélo, « destinés à des aéronefs civils » pour une enceinte.
"""
from server.tariff.engine import propose_classement
from server.tariff.profondeur import plafonner
from server.tariff.search import rechercher, rechercher_dans


def _cand(code: str, code10: str, confiance: float = 0.6) -> dict:
    return {'code': code, 'code10': code10, 'confiance': confiance,
            'designation': '', 'raisons': [], 'statut': 'propose'}


# --- classement à l'intérieur d'un champ délimité par le mapping objet ---

def test_rechercher_dans_ordonne_par_le_moteur_pas_par_le_code():
    # Avant V3.10.12, le champ 9506 était listé par ordre alphabétique : le
    # premier code venu (9506 11 10 « Skis de fond ») était proposé pour un
    # ballon. Le scoring par désignation doit sortir les skis du top.
    r = rechercher_dans(['ballon', 'ballon sphérique gris avec le texte Adidas'], ['9506'])
    assert r['statut'] == 'candidats'
    codes = [c['code'] for c in r['candidats']]
    assert codes[0].startswith('9506 6')       # articles de sport, balles/ballons
    assert not any(c.startswith('9506 11') for c in codes)  # plus de skis


def test_ballon_propose_les_ballons_gonflables():
    # Le départage final (fraction la plus courte) est fait par le garde-fou :
    # « gonflables » (9506 62) avant « Balles de tennis » (9506 61).
    r = propose_classement({'objet': 'ballon'},
                           'Cette image montre un ballon sphérique gris avec le texte Adidas', [])
    assert r['candidats'][0]['code'].startswith('9506 62')


def test_rechercher_dans_champ_vide_ne_devine_pas():
    r = rechercher_dans(['xyzzy'], ['9506'])
    assert r['statut'] == 'aucun_resultat'
    assert r['candidats'] == []


def test_marteau_propose_les_marteaux_pas_les_outils_de_percage():
    r = propose_classement({'objet': 'marteau'}, 'un marteau à manche en bois', [])
    assert r['candidats'][0]['code'].startswith('8205 20')  # marteaux et masses


def test_raquette_de_tennis_n_est_pas_une_balle_de_tennis():
    # 9506 61 = balles de tennis ; les raquettes sont en 9506 51.
    r = propose_classement({'objet': 'raquette'}, 'une raquette de tennis Wilson', [])
    assert r['candidats'][0]['code'].startswith('9506 51')


# --- garde-fou de profondeur ---

def test_clause_destination_non_attestee_ramene_a_la_position():
    candidats = [_cand('8518 22 00 10', '8518220010')]
    sortie, questions = plafonner(candidats, ['une enceinte Bluetooth noire'])
    assert sortie[0]['code'] == '8518'
    assert sortie[0]['niveau_justifie'] == 4
    assert sortie[0]['subdivisions'][0]['code'] == '8518 22 00 10'
    assert questions[0]['champ'] == 'destination'


def test_clause_attestee_par_les_preuves_conserve_le_code():
    candidats = [_cand('8518 22 00 10', '8518220010')]
    sortie, questions = plafonner(
        candidats, ['haut-parleurs destinés à des aéronefs civils'])
    assert sortie[0]['code'] == '8518 22 00 10'
    assert not questions


def test_origine_non_attestee_ramene_a_la_position():
    # Le TARIC subdivise les bicyclettes par origine : la photo ne la donne pas.
    candidats = [_cand('8712 00 30 10', '8712003010')]
    sortie, questions = plafonner(candidats, ['un vélo de course bleu'])
    assert sortie[0]['code'] == '8712'
    assert any(q['champ'] == 'origine' for q in questions)


def test_freres_d_une_position_repliee_sont_regroupes_en_subdivisions():
    candidats = [_cand('8518 22 00 10', '8518220010'),
                 _cand('8518 30 00 10', '8518300010')]
    sortie, questions = plafonner(candidats, ['une enceinte Bluetooth'])
    assert len(sortie) == 1 and sortie[0]['code'] == '8518'
    assert len(sortie[0]['subdivisions']) == 2
    assert len(questions) == 1


def test_notes_explicatives_ne_sont_pas_plafonnees():
    # La note officielle cite le code : le critère est écrit, pas à déduire.
    candidats = [_cand('8516 10 11', '8516101100')]
    sortie, questions = plafonner(candidats, ['bouilloire électrique'], 'notes_explicatives')
    assert sortie[0]['code'] == '8516 10 11'
    assert not questions


def test_recherche_ouverte_inchangee_par_le_garde_fou():
    # `rechercher` reste le moteur complet : la garde-fou ne s'applique qu'au
    # moteur tarifaire, pas à la recherche par désignation elle-même.
    r = rechercher(['casque audio', 'casque circum-aural noir', '', 'SONY WH-1000'])
    assert r['candidats'][0]['code'].startswith('8518')


# --- corrections de mapping mesurées sur le banc de photos ---

def test_lunettes_de_soleil_relevent_de_9004_pas_des_montures():
    # 9003 = montures et parties ; une paire de solaires complète = 9004.
    r = propose_classement({'objet': 'lunettes de soleil'},
                           'lunettes de soleil Ray-Ban Aviator', ['# LUNETTES'])
    assert r['candidats'][0]['code'].startswith('9004')


def test_fauteuil_est_un_siege_pas_un_autre_meuble():
    # La famille « meubles » classait un fauteuil en 9403 (autres meubles en
    # métal) ; les sièges relèvent de 9401.
    r = propose_classement({'objet': 'fauteuil'}, 'un meuble en forme de fauteuil IKEA', [])
    assert r['candidats'][0]['code'].startswith('9401')


def test_etiquette_ocr_precise_une_nature_vague():
    # Nature « outil » (vision) + étiquette « # PERCEUSE » : la preuve texte
    # désigne la famille 8467 au lieu des outils de forage 8207.
    r = propose_classement({'objet': 'outil'}, 'une batterie Bosch GSR 18V',
                           ['# PERCEUSE', 'Bosch GSR 18V'])
    assert r['candidats'][0]['code'].startswith('8467')


def test_etiquette_ocr_ne_contredit_pas_une_nature_precise():
    # Une nature déjà précise garde la main : l'OCR ne la remplace pas.
    r = propose_classement({'objet': 'chaussure de sport'},
                           'chaussure en maille textile', ['# PERCEUSE'])
    assert r['candidats'][0]['code'].startswith('6404')
