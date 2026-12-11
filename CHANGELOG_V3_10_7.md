# V3.10.7 — Limitation de débit par clé API (§9.1)

**Date** : 11 décembre 2026

Deuxième morceau du backlog d'exploitation. La limitation était **par IP**
uniquement : plusieurs clients derrière la même adresse (NAT d'entreprise,
réseau mobile, reverse proxy mal configuré) partageaient un seul quota de
60 requêtes/minute, alors qu'un seul client pouvait contourner la limite en
changeant d'adresse.

## ✅ Nouveautés

### 1. Deux quotas, deux portées

| Variable | Portée | Défaut |
|---|---|---|
| `RITA_RATE_LIMIT_API_KEY` | par clé API **validée** | 600 req/min |
| `RITA_RATE_LIMIT` | par IP (sans clé valide) | 60 req/min |

- Une clé n'ouvre un quota dédié que si `RITA_API_AUTH_ENABLED=1` **et** si elle
  correspond à `RITA_API_KEY`. Sans cette règle, il suffisait d'inventer une clé
  par requête pour obtenir un quota neuf à chaque fois : les clés invalides
  retombent donc sur le quota de l'IP (test dédié).
- L'identité de stockage est l'empreinte SHA-256 tronquée de la clé, jamais la
  clé elle-même : rien de sensible en mémoire, dans les en-têtes ou dans
  `/metrics` (test dédié).
- Nouvel en-tête `X-RateLimit-Scope: cle|ip` pour que le client sache quel quota
  s'applique ; `X-RateLimit-Limit` reflète le plafond réellement appliqué.

### 2. Corrections attenantes

- **`0` désactive réellement** la limitation : `.env.example` l'annonçait depuis
  V3.8, mais `len(requêtes) >= 0` refusait *toutes* les requêtes. Un plafond à 0
  laisse désormais passer, et les en-têtes `X-RateLimit-*` sont omis.
- `/health` expose `rate_limit_per_api_key` en plus de `rate_limit`.
- `/metrics` expose `rita_limite_debit_par_minute{portee="ip"|"cle"}` et
  `rita_limites_atteintes_total{identite="ip"|"cle"}` : on voit maintenant
  combien de requêtes chaque quota rejette.
- `SecurityMiddleware` (classe combinée, non branchée dans `main.py`) alignée sur
  la nouvelle API pour ne pas laisser de code mort incohérent.

## ⚠️ Points à connaître

- Les compteurs de quota restent **en mémoire, par processus** : avec plusieurs
  workers uvicorn, chaque worker applique le plafond de son côté (à agréger ou à
  déporter vers Redis le jour où l'API est répliquée).
- Une même clé utilisée depuis plusieurs IP partage un quota unique — c'est le
  comportement voulu, mais à savoir pour les clients multi-postes.
- La clé passée en **query string** (`?api_key=`) est acceptée comme avant, mais
  elle apparaît alors dans les journaux d'accès du proxy : préférer l'en-tête.

## 🧪 Tests

`python -m pytest tests sources_tarifaires/tests` → **146 passed, 2 xfailed**
(9 nouveaux dans `tests/test_rate_limit.py`) :

- quota par clé validée, et deux clés valides avec des quotas distincts ;
- clé invalide ou absente → quota de l'IP (changer de clé ne contourne rien) ;
- authentification désactivée → une clé n'ouvre aucun quota dédié ;
- plafond 0 = limitation désactivée ;
- en-têtes `X-RateLimit-*` et `X-RateLimit-Scope` ;
- la clé n'apparaît ni dans les en-têtes, ni dans le corps d'un 429, ni dans
  `/metrics` ;
- refus comptés par type de quota dans les métriques.

Vérifié sur l'application réelle (authentification simulée, quota clé 3/min,
quota IP 2/min) : `[200, 200, 200, 429]` avec une clé valide, puis repli sur le
quota IP avec une clé invalide.
