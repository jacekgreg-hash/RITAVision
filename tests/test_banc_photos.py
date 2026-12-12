"""Banc de non-régression du classement sur les preuves de 20 photos réelles.

Les preuves (objet, marque, légende, OCR) sont celles enregistrées par
`tests/manual/test_20images.py` dans `data/test_20images/rapport.json`. Le test
ne relance ni la vision ni l'OCR : il mesure le CLASSEMENT sur des preuves
figées, seule partie qui dérivait sans que rien ne le signale (V3.10.12 :
« Skis de fond » pour un ballon).

Les attendus sont au niveau POSITION (4 chiffres) : le sous-code dépend de
critères que la photo ne porte pas (matière, origine, fonction), et c'est au
moteur de les demander plutôt que de les deviner.
"""
from pathlib import Path

import pytest

from server.tariff.engine import propose_classement

RAPPORT = Path('data/test_20images/rapport.json')

# image -> préfixes de position acceptés
ATTENDUS = {
    'ballon': ('9506',),
    'casque_audio': ('8518',),
    'casque_velo': ('6506',),
    'chaussure_sport': ('6402', '6403', '6404'),   # selon la matière de la tige
    'clavier': ('8471',),
    'enceinte': ('8518',),
    'fauteuil': ('9401',),
    'imprimante': ('8443',),
    'jouet_lego': ('9503',),
    'lunettes': ('9004',),
    'marteau': ('8205',),
    'montre': ('9101', '9102'),                    # selon la matière du boîtier
    'montre_connectee': ('8517', '9102'),          # selon la fonction de communication
    'perceuse': ('8467',),
    'raquette_tennis': ('9506',),
    'sac': ('4202',),
    'smartphone': ('8517',),
    'table': ('9403',),
    'valise': ('4202',),
    'velo': ('8712',),
}

pytestmark = pytest.mark.skipif(
    not RAPPORT.exists(),
    reason='rapport du banc de 20 images absent — lancer tests/manual/test_20images.py')


def _rapport() -> list[dict]:
    import json
    with open(RAPPORT, encoding='latin-1') as f:
        return json.load(f)['resultats']


@pytest.mark.parametrize('image,attendus', sorted(ATTENDUS.items()))
def test_position_attendue_sur_preuves_reelles(image, attendus):
    lignes = {r['image']: r for r in _rapport()}
    assert image in lignes, f'{image} absente du rapport'
    r = lignes[image]
    resultat = propose_classement(
        {'objet': r.get('objet'), 'marque': r.get('marque')},
        r.get('legende') or '',
        r.get('ocr') or [])
    assert resultat['candidats'], f'{image} : aucune proposition'
    top = resultat['candidats'][0]['code'].replace(' ', '')
    assert top.startswith(attendus), (
        f'{image} : position {top} au lieu de {attendus} '
        f'({resultat["candidats"][0]["designation"][-60:]})')


def test_aucune_proposition_n_est_un_code_par_origine_ou_destination():
    """Le garde-fou de profondeur doit tenir sur les 20 cas, sans exception."""
    for r in _rapport():
        resultat = propose_classement(
            {'objet': r.get('objet'), 'marque': r.get('marque')},
            r.get('legende') or '',
            r.get('ocr') or [])
        for c in resultat['candidats']:
            design = (c.get('designation') or '').lower()
            assert 'du sri lanka' not in design, (r['image'], c['code'])
            assert 'aéronefs civils' not in design, (r['image'], c['code'])
