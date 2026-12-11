"""Banc de non-régression du classement de la couche sources tarifaires.

Dix produits courants dont le code attendu est connu. Le banc tourne sur la base
réelle (`data/sources_tarifaires.sqlite`, générée par
`python -m sources_tarifaires.import_sources depuis-tarif`) et sur le moteur de
recherche par désignation (`server/tariff/search.py`), et il est ignoré quand la
base est absente.

Chaque cas accepte une ou plusieurs positions : quand le code exact dépend d'une
information que l'analyse ne porte pas encore, on vérifie la famille, pas un
choix arbitraire. Exemple : « montre-bracelet » relève de 9101 (boîtier en métal
précieux) ou 9102 (autres boîtiers) — la matière du boîtier n'est pas connue à
ce stade, donc les deux sont acceptées.

État à V3.10.9 : 10/10 en top-1 et en top-5.
Historique : 4/10 et 8/10 avec l'heuristique locale (V3.10.3), puis 8/10 et
8/10 après bascule sur le moteur (V3.10.5).
"""
from pathlib import Path

import pytest

from sources_tarifaires import config
from sources_tarifaires.service import rechercher_preuves

# (objet, description, préfixes acceptés du code attendu)
CAS = [
    ('marteau', 'marteau en acier à manche en bois', ('8205',)),
    ('tasse', 'tasse en céramique pour boisson', ('6912',)),
    ('montre', 'montre-bracelet à quartz', ('9101', '9102')),
    ('chaussure de sport', 'chaussure de sport en cuir', ('6403',)),
    ('couteau de table', 'couteau de table en acier inoxydable', ('8211',)),
    ('parapluie', 'parapluie à manche télescopique', ('6601',)),
    ('lunettes de soleil', 'lunettes de soleil à verres teintés', ('9004',)),
    ('sac à main', 'sac à main en cuir', ('4202',)),
    ('téléphone portable', 'téléphone portable smartphone', ('8517',)),
    ('brosse à dents', 'brosse à dents en plastique', ('9603',)),
]

# Planchers agrégés : ils ne peuvent que monter. Le top-1 garde un point de
# marge (les désignations TARIC évoluent à chaque extraction) ; le détail cas
# par cas reste, lui, strict.
TOP1_MIN = 9
TOP5_MIN = 10

pytestmark = pytest.mark.skipif(
    not Path(config.SOURCES_DB_PATH).exists(),
    reason='base des sources tarifaires absente — lancer '
           'python -m sources_tarifaires.import_sources depuis-tarif')


def _codes(objet: str, description: str) -> list[str]:
    resultat = rechercher_preuves(objet, description, '2026-12-09')
    return [n['code'].replace(' ', '') for n in resultat['nomenclatures']]


@pytest.mark.parametrize('objet, description, attendus', CAS, ids=[c[0] for c in CAS])
def test_code_attendu_dans_le_top5(objet, description, attendus):
    codes = _codes(objet, description)
    assert codes, f'aucun candidat pour « {objet} »'
    assert any(c.startswith(attendus) for c in codes), \
        f'{codes} ne contient aucune position de {attendus}'


def test_planchers_agreges():
    """Le classement ne doit pas régresser globalement (top-1 et top-5)."""
    top1 = top5 = 0
    for objet, description, attendus in CAS:
        codes = _codes(objet, description)
        top5 += any(c.startswith(attendus) for c in codes)
        top1 += bool(codes) and codes[0].startswith(attendus)
    assert top5 >= TOP5_MIN, f'top-5 {top5}/{len(CAS)} < {TOP5_MIN}'
    assert top1 >= TOP1_MIN, f'top-1 {top1}/{len(CAS)} < {TOP1_MIN}'
