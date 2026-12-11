# V3.10.3 — La preuve est pondérée par sa méthode, pas seulement par sa source

**Date** : 11 décembre 2026

La V3.10 donnait à toute nomenclature EUR-Lex la confiance 0.90 et le rôle
`support`, même quand le code venait d'un simple recouvrement de mots. Mesure
sur 10 produits courants dont le code est connu : le premier candidat est faux
**6 fois sur 10** (`brosse à dents` → 4417 « manches d'outils », `téléphone
portable` → 8424, `montre` → 9113 « bracelets »). Autrement dit, une erreur de
rapprochement entrait dans la fusion avec la confiance d'un texte officiel,
alors que le §29 veut que l'outil *propose* un classement, sans l'établir.

## ✅ Nouveautés

### 1. Confiance plafonnée pour un code proposé par rapprochement (`service.py`)

- Nouvelle constante `CONFIANCE_RAPPROCHEMENT = 0.45` : un code candidat issu de
  la recherche par désignation est une preuve **faible**, quel que soit le poids
  juridique de sa source.
- Ce plafond est levé (**0.90, rôle `support`**) uniquement quand un RTC couvre
  précisément ce code : un RTC tranche le classement d'un bien précis.
- Une **note explicative ne corrobore pas** un code : elle documente une
  position et ses sous-positions, elle ne classe pas l'article.

### 2. Même règle pour les avis de classement

- Un RTC rattaché au code candidat garde 0.60 / `support` (poids 3).
- Un RTC retenu parce que sa description recoupe deux mots de l'analyse, mais
  rattaché à un autre code, retombe à 0.45 / `faible` : il ne dit rien du code
  proposé.

## 📊 Effet mesuré (base réelle)

`brosse à dents en plastique` : `4417 00 00` (faux) passe à 0.45 `faible`,
tandis que `9603 29 30` et `9603 21 00` — corroborés par des RTC — ressortent à
0.90 `support`. La fusion reçoit donc le bon signal en tête, sans qu'aucun code
faux ne soit présenté comme établi.

`marteau` : `8205 20 00` 0.90 `support` (couvert par deux RTC), les positions
voisines à 0.45 `faible`.

## ⚠️ Points à connaître

- Le plafond 0.45 ne corrige pas le classement lui-même (top-1 exact 4/10 sur le
  banc) : il empêche seulement une erreur de rapprochement d'être présentée comme
  une preuve forte. L'amélioration du classement reste à faire.
- Les textes normatifs conservent 0.90 `support` : leur contenu est officiel, ce
  sont eux qui portent la valeur documentaire de la couche.

## 🧪 Tests

`python -m pytest tests sources_tarifaires/tests` → **124 passed** (4 nouveaux
dans `tests/test_fusion_sources.py`, plus le test de câblage mis à jour) :

- candidat non corroboré → 0.45 `faible`, même avec une source de poids 1 ;
- candidat corroboré par un RTC → 0.90 `support` ;
- note explicative couvrant le code → ne relève pas sa confiance ;
- RTC rattaché à un autre code → 0.45 `faible` ;
- `fuse()` transporte désormais une preuve faible sans la promouvoir.
