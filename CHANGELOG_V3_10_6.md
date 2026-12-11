# V3.10.6 — Métriques Prometheus pour l'exploitation (§9.1)

**Date** : 11 décembre 2026

Premier morceau du backlog d'exploitation listé par le rapport V3.9.0
(« métriques Prometheus », « rate limiting par clé », « JWT », « documentation
de déploiement »). Sans métriques, rien n'était observable en production : on
savait qu'un rate limiting existait, pas combien de requêtes il rejetait.

## ✅ Nouveautés

### 1. `/metrics` au format d'exposition Prometheus (`server/security/metrics.py`)

- **Aucune dépendance nouvelle** : le format texte 0.0.4 tient en quelques
  lignes, et le dépôt reste stdlib-first (`rate_limit.py` l'impose déjà).
- Séries exposées :
  - `rita_requetes_total{method,path,status}` (compteur) ;
  - `rita_duree_requete_secondes_sum|_count{path}` ;
  - `rita_uptime_secondes` ;
  - posture de sécurité : `rita_authentification_active`,
    `rita_journalisation_acces_active`, `rita_limite_debit_par_minute` — de quoi
    alerter sur une instance de production qui tourne sans authentification.
- **Cardinalité bornée** : l'étiquette `path` porte le *gabarit* de route
  (`/api/v1/history/{analysis_id}`), jamais l'URL brute ; une requête inconnue
  tombe dans la série `autre`. Un client ne peut donc pas créer de séries à
  volonté en inventant des chemins.
- **Rejets attribuables** : un 429 ou un 401/403 est produit par un middleware,
  avant tout routage ; le gabarit est alors retrouvé en confrontant le scope aux
  routes déclarées, sinon ces rejets se seraient tous retrouvés dans `autre`.

### 2. Branchement

- `MetricsMiddleware` ajouté **en premier** dans `server/main.py` (le plus
  extérieur) : il compte donc aussi les réponses des autres middlewares.
- `/metrics` n'est pas public : quand `RITA_API_AUTH_ENABLED=1`, le scrape doit
  fournir `X-API-Key`. Il est en revanche exclu de la limitation de débit, pour
  qu'un scrape toutes les 15 s ne consomme pas le quota d'une IP partagée.
- `RITA_METRICS=0` désactive l'endpoint (404) ; le comptage interne reste sans
  effet mesurable.

## ⚠️ Points à connaître

- Compteurs **en mémoire, par processus** : derrière plusieurs workers uvicorn,
  chaque worker expose ses propres compteurs (comportement habituel d'un
  exporter applicatif ; à agréger côté Prometheus).
- Le comptage n'est pas persistant : un redémarrage remet les séries à zéro.
- Rien n'est exporté vers un collecteur externe : c'est le scrape Prometheus
  qui fait le travail.

## 🧪 Tests

`python -m pytest tests sources_tarifaires/tests` → **138 passed, 2 xfailed**
(5 nouveaux dans `tests/test_metrics.py`) :

- comptage des requêtes et de la durée ;
- cardinalité bornée (deux URL inventées → une seule série `autre`) ;
- 429 de la limitation de débit compté, attribué à sa route ;
- 401 d'authentification compté, à côté du 200 autorisé ;
- gauges de posture de sécurité présentes et valides.

Vérifié aussi sur l'application réelle : `GET /metrics` répond 200 en
`text/plain; version=0.0.4`, et les séries `/health` et `/metrics` apparaissent
après deux requêtes.
