"""Banc de non-régression du classement de la couche sources tarifaires.

Dix produits courants dont le code attendu est connu, avec deux niveaux de
garde :

* **acquis** : le code attendu doit figurer dans le top-5 (vérifié cas par cas) ;
* **objectif** : les cas encore manqués sont marqués `xfail` — ils documentent
  la cible sans bloquer, et signalent un XPASS le jour où ils passent.

Le banc tourne sur la base réelle (`data/sources_tarifaires.sqlite`, générée
par `python -m sources_tarifaires.import_sources depuis-tarif`) et est ignoré
quand elle est absente.

Mesure de départ (V3.10.5, scoring du moteur) : top-5 8/10, top-1 8/10.
Avant la bascule sur le moteur (V3.10.3, heuristique locale) : top-1 4/10.
"""
from pathlib import Path

import pytest

from sources_tarifaires import config
from sources_tarifaires.service import rechercher_preuves

# (objet, description, préfixe du code attendu, présent dans le top-5 ?)
CAS = [
    ('marteau', 'marteau en acier à manche en bois', '8205', True),
    ('tasse', 'tasse en céramique pour boisson', '6912', True),
    ('montre', 'montre-bracelet à quartz', '9102', False),
    ('chaussure de sport', 'chaussure de sport en cuir', '6403', True),
    ('couteau de table', 'couteau de table en acier inoxydable', '8211', True),
    ('parapluie', 'parapluie à manche télescopique', '6601', True),
    ('lunettes de soleil', 'lunettes de soleil à verres teintés', '9004', False),
    ('sac à main', 'sac à main en cuir', '4202', True),
    ('téléphone portable', 'téléphone portable smartphone', '8517', True),
    ('brosse à dents', 'brosse à dents en plastique', '9603', True),
]

# Planchers agrégés : ils ne peuvent que monter.
TOP1_MIN = 8
TOP5_MIN = 8

pytestmark = pytest.mark.skipif(
    not Path(config.SOURCES_DB_PATH).exists(),
    reason='base des sources tarifaires absente — lancer '
           'python -m sources_tarifaires.import_sources depuis-tarif')


def _codes(objet: str, description: str) -> list[str]:
    resultat = rechercher_preuves(objet, description, '2026-12-09')
    return [n['code'].replace(' ', '') for n in resultat['nomenclatures']]


@pytest.mark.parametrize('objet, description, attendu, acquis', CAS,
                         ids=[c[0] for c in CAS])
def test_code_attendu_dans_le_top5(objet, description, attendu, acquis):
    if not acquis:
        pytest.xfail(f'objectif : le code {attendu} doit entrer dans le top-5')
    codes = _codes(objet, description)
    assert codes, f'aucun candidat pour « {objet} »'
    assert any(c.startswith(attendu) for c in codes), f'{codes} ne contient pas {attendu}'


def test_planchers_agreges():
    """Le classement ne doit pas régresser globalement (top-1 et top-5)."""
    top1 = top5 = 0
    for objet, description, attendu, _acquis in CAS:
        codes = _codes(objet, description)
        top5 += any(c.startswith(attendu) for c in codes)
        top1 += bool(codes) and codes[0].startswith(attendu)
    assert top5 >= TOP5_MIN, f'top-5 {top5}/{len(CAS)} < {TOP5_MIN}'
    assert top1 >= TOP1_MIN, f'top-1 {top1}/{len(CAS)} < {TOP1_MIN}'
