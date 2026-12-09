"""Lexique partagé : descripteurs de légende sans valeur douanière.

SOURCE UNIQUE pour les mots de légende (couleurs, mesures, formes, aspects)
qui polluent la recherche tarifaire — « couleur » faisait classer une tasse
en 3207 (couleurs préparées) au lieu de 6912 (vaisselle céramique).

Deux consommateurs :
- server/tariff/search.py     -> STOPWORDS (formes normalisées sans accents) ;
- server/tariff/engine.py     -> _MOTS_VIDES_LEGENDE (formes accentuées).

Ajouter un mot ici l'exclut des DEUX filtres — plus de divergence entre les
deux listes (cause racine du bug « couleur -> 3207 »).
"""

# Descripteurs visuels / mesures / formes — jamais le nom d'une marchandise.
DESCRIPTEURS = (
    # couleurs et aspects
    'couleur', 'couleurs', 'teinte', 'teintes', 'aspect', 'finition', 'apparence',
    'lisse', 'brillant', 'brillante', 'mat', 'mate', 'pâle', 'pale',
    # mesures
    'taille', 'poids', 'dimension', 'hauteur', 'largeur', 'longueur',
    'épaisseur', 'epaisseur', 'diamètre', 'diametre', 'nuance',
    # matière/modèle génériques (pas le nom d'un produit)
    'matière', 'matiere', 'modèle', 'modele', 'matériau', 'materiau', 'matériel', 'materiel',
    # formes
    'ronde', 'cylindrique', 'rectangulaire', 'ovale', 'carré', 'carre', 'carrée', 'carree',
    'plat', 'plate', 'petit', 'petite', 'grand', 'grande',
    # contenant/emballage génériques
    'présentation', 'presentation', 'emballage', 'contenant', 'support',
    'cadre', 'couverture', 'reliure',
    # divers mots de légende
    'principale', 'principales', 'principal', 'principaux',
    'intérieur', 'interieur', 'extérieur', 'exterieur', 'surface',
)


def descripteurs_normalises() -> frozenset[str]:
    """Formes normalisées (sans accents, pluriel retiré) pour search.STOPWORDS."""
    import re
    import unicodedata

    out = set()
    for mot in DESCRIPTEURS:
        m = unicodedata.normalize('NFD', mot.strip().lower())
        m = ''.join(c for c in m if unicodedata.category(c) != 'Mn')
        m = re.sub(r'[^a-z0-9-]', '', m)
        if m:
            out.add(m)
            if len(m) > 3 and (m.endswith('s') or m.endswith('x')):
                out.add(m[:-1])
    return frozenset(out)
