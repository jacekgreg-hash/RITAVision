# V3.10.9 — Deux bugs de classement corrigés, banc des sources à 10/10

**Date** : 11 décembre 2026

Les deux cas laissés en `xfail` dans le banc des sources (`montre-bracelet` →
9102, `lunettes de soleil` → 9004) n'étaient pas deux mauvaises réponses
isolées : chacune cachait un défaut du moteur de recherche par désignation.

## ✅ Corrections

### 1. Pluriel à l'intérieur des composés à trait d'union (`search._normalise`)

La normalisation ne retirait le « s »/« x » final qu'en fin de mot : les
désignations officielles disent « **Montres-bracelets** », l'analyse dit
« montre-bracelet », et les deux ne se rencontraient **jamais**. Le pluriel est
désormais retiré segment par segment (`_singulier`).

### 2. Le rerank sémantique départage, il ne renverse plus (`semantic.py`)

Sur « lunettes de soleil », le scoring lexical plaçait correctement 9004
(lunettes) devant 9003 (montures) — 36,4 contre 34,0. Le rerank ajoutait ensuite
`SEM_WEIGHT × 0,1 × similarité`, soit jusqu'à **+10 points** (poids 100), et la
position « Montures de lunettes » obtenait 0,73 de similarité contre 0,41 pour
« Lunettes (…) » : +7 points, les montures passaient devant.

L'apport sémantique est plafonné à `BANDE_SEMANTIQUE` (5 %) du meilleur score
lexical. Il continue de trancher les candidats proches — son rôle depuis
V3.9.6 — mais ne peut plus effacer un écart lexical.

### 3. « montre » : mot de légende ou marchandise

`montre` est un mot de légende (« la photo **montre** … »), donc filtré : sur
« montre-bracelet à quartz », la nature était vide et c'est « quartz » qui
classait (2506, quartz brut). Nouvelle règle : un mot ambigu de la liste
`MOTS_NATURE_AMBIGUS` est conservé **uniquement s'il ouvre le texte de nature**
— là, c'est la marchandise. Vérifié : une légende « La photo montre un objet
métallique » ne fait toujours pas remonter d'horlogerie.

### 4. « quartz » entre dans `MATIERES`

C'est une matière (2506), pas une marchandise d'horlogerie ; il rejoint acier,
céramique, verre… et pèse donc moins qu'un nom de produit.

## 📊 Effet mesuré

| Banc | Avant | Après |
|---|---|---|
| `test_classement_banc.py` (10 produits) top-1 | 8/10 | **10/10** |
| idem top-5 | 8/10 | **10/10** |
| `tools/banc_ambiguites.py` (12 cas) | 4/12 | 4/12 |

Aucune régression sur les 12 cas d'ambiguïté, et un cas s'améliore en nature :
« vase » passe de 0603 (fleurs) à 7016 (verre) — toujours pas 7013, mais plus
proche de la matière réelle.

## 🧪 Tests

`python -m pytest tests sources_tarifaires/tests` → **149 passed** (les 2 `xfail`
du banc sont devenus des cas acquis ; plus aucun `xfail` dans le dépôt).

Le banc accepte désormais plusieurs positions quand le code exact dépend d'une
information absente de l'analyse : `montre-bracelet` vaut 9101 (boîtier en métal
précieux) ou 9102 (autres boîtiers), la matière du boîtier n'étant pas connue à
ce stade. Les planchers agrégés passent à top-1 ≥ 9/10 et top-5 ≥ 10/10 (un
point de marge sur le top-1 pour les mises à jour de l'extraction TARIC), le
détail cas par cas restant strict.
