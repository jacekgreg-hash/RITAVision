# V3.10.5 — Le classement des sources utilise le moteur tarifaire

**Date** : 11 décembre 2026

La couche `sources_tarifaires` maintenait sa propre heuristique de classement
(tokenisation, pondération par rareté, normalisation de longueur) : deux
implémentations du même travail, et un top-1 exact de 4/10 sur le banc de dix
produits courants. Le scoring du moteur tarifaire (`server/tariff/search.py`)
est désormais la seule implémentation ; la couche des sources ne fait plus que
valider et enrichir ses propositions.

## ✅ Nouveautés

### 1. Les positions candidates viennent de `server/tariff/search.py`

- `service._proposer()` appelle `rechercher([objet, description])` avec deux
  textes (la nature puis la description) et conserve l'ordre du moteur.
  Mesure sur le banc : **top-1 8/10** (contre 4/10) et top-5 8/10.
  Variante retenue après essai de trois alimentations : passer la description
  seule en second texte (`[objet, description]`) donne 8/10 ; l'objet seul en
  tête (`[objet + description, description]`) tombe à 7/10 en perdant
  `marteau`.
- Suppression de l'heuristique locale : plus de tokenisation des 17 817
  libellés, plus de calcul de fréquence, plus de `POIDS_OBJET` — le module
  `search.py` apporte en plus ce que l'heuristique n'avait pas (mots de la
  nature, gating par chapitre, bonus de position, rerank sémantique).
- `_proposer()` demande 10 candidats pour n'en garder que 5 : le filtre de
  validité de la base peut en écarter (code retiré, période non couverte).

### 2. La base ne classe plus, elle contrôle et enrichit

- Chaque code proposé est vérifié par `filtre_validite` : un code absent de la
  base ou non applicable à la date d'opération est écarté.
- `libelle`, `niveau` et `code_parent` sont lus dans la base ; `score_pertinence`
  porte désormais la **confiance du moteur** (0 à 1, au lieu d'un score de
  recouvrement maison) et le champ `raisons` expose les mots qui ont fait
  proposer le code.

### 3. Tests isolés de l'index réel

- Nouvelle fixture partagée (`conftest.py` racine) `moteur_designation_sur_base` :
  les tests qui tournent sur une base temporaire de quelques codes voient le
  moteur proposer ces codes, au lieu de dépendre de l'index TARIC (12 Mo) et de
  la variance du scoring. Appliquée à `test_sources_tarifaires.py`,
  `test_fusion_sources.py` et `test_analysis_route_tarif.py`.
- Le banc de bout en bout (`test_classement_banc.py`) utilise, lui, le vrai
  moteur : planchers relevés à **top-1 ≥ 8/10 et top-5 ≥ 8/10**, `marteau` et
  `tasse` passés en acquis, `montre` (9102) et `lunettes de soleil` (9004)
  restant en objectif.

## 📋 Décisions

- **Pas de remontée des notes vers les positions ancêtres** : mesuré sans effet
  (14 → 14 notes sur les dix cas du banc), donc écarté plutôt que codé.
- La couche des sources dépend désormais de l'index du moteur : la première
  analyse d'un processus paie sa construction (~5,6 s pour 16 725 codes), coût
  déjà supporté par le moteur tarifaire lui-même dans `/api/v1/analysis`.

## ⚠️ Points à connaître

- Coût par analyse : ~0,55 s sur la base réelle (contre 0,48 s), dont 50 à
  130 ms de scoring du moteur.
- Restent faux sur le banc : `montre-bracelet` (le mot « quartz » tire vers les
  quartz/verres 2506/7002) et `lunettes de soleil` (montures 9003 devant les
  lunettes 9004). Ces deux cas sont figés en objectif, pas contournés ici.

## 🧪 Tests

`python -m pytest tests sources_tarifaires/tests` → **133 passed, 2 xfailed**.

La route `/api/v1/analysis` a été revérifiée sur la base réelle avec le moteur
branché : HTTP 200, cinq candidats dont `8205 20 00` en tête pour un marteau,
cinq avis, textes NENC liés, ~0,55 s après la première analyse.
