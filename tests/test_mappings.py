"""Audit de cohérence des mappings objet → codes (V3.10.13).

`_OBJETS_VERS_CODES` est une table écrite à la main, jamais confrontée à la
nomenclature. Trois entrées visaient un champ qui ne cite jamais l'objet, et
c'était le symptôme d'une erreur de chapitre : « scie » et « clé » -> 8205
(outils de perçage), « brosse à dents » -> 9608 (stylos). Un champ qui ne parle
pas de l'objet ne peut pas le contenir.

Le vocabulaire douanier diffère du français courant (« casque » -> « coiffures
de sécurité », « fauteuil » -> « sièges ») : les alias sont donc déclarés
explicitement, un par mot réellement employé par la nomenclature.
"""
from server.tariff.engine import _OBJETS_VERS_CODES
from server.tariff.search import SYNONYMES, _index, _vocabulaire

ALIAS = {
    'casque de protection': ('coiffure',),
    'trottinette': ('cycle', 'cyclomoteur'),
    'ordinateur': ('information',),
    'tablette': ('information',),
    'souris': ('entree',),
    'vase': ('verre',),
    'shampoing': ('shampooing',),
    'télécommande': ('radiotelecommande',),
    'serviette': ('linge',),
    'fauteuil': ('siege',),
    'chaise': ('siege',),
    'canape': ('siege',),
    'tournevis': ('outil',),
    'clé usb': ('dispositif',),
}


def _attendus(objet: str) -> set[str]:
    """Mots qui, d'après le vocabulaire de la nomenclature, désignent l'objet."""
    mots = set(_vocabulaire(objet))
    for mot in list(mots):
        mots.update(SYNONYMES.get(mot, ()))
    mots.update(_vocabulaire(' '.join(ALIAS.get(objet, ()))))
    return mots


def test_aucun_mapping_ne_vise_un_champ_muet_sur_l_objet():
    codes, _, _ = _index()
    fautifs = []
    for objet, prefixes in _OBJETS_VERS_CODES.items():
        champ = [c for c in codes if any(c['code10'].startswith(p) for p in prefixes)]
        assert champ, f'{objet} : aucun code ne commence par {prefixes}'
        attendus = _attendus(objet)
        cites = set()
        for c in champ:
            cites |= attendus & set(_vocabulaire(c['designation']))
        if not cites:
            fautifs.append((objet, prefixes))
    assert not fautifs, (
        'mappings dont le champ ne cite jamais l\'objet (chapitre probablement faux) : '
        + ', '.join(f'{o} -> {p}' for o, p in fautifs))


def test_alias_declares_correspondent_a_un_mot_reel():
    """Un alias qui ne sert à rien est une ligne morte : il doit exister."""
    codes, _, _ = _index()
    vocabulaire_nomenclature = set()
    for c in codes:
        vocabulaire_nomenclature |= set(_vocabulaire(c['designation']))
    inutiles = {o: [a for a in _vocabulaire(' '.join(alias)) if a not in vocabulaire_nomenclature]
                for o, alias in ALIAS.items()}
    inutiles = {o: a for o, a in inutiles.items() if a}
    assert not inutiles, f'alias absents de la nomenclature : {inutiles}'
