# V3.10.8 — Documentation de déploiement et fichiers prêts à adapter

**Date** : 11 décembre 2026

Troisième morceau du backlog d'exploitation : « documentation de déploiement
(Docker, Nginx) ». Le README expliquait comment lancer l'outil sur un poste,
pas comment le mettre en service — ni quoi vérifier une fois en place.

## ✅ Nouveautés

### 1. `docs/DEPLOIEMENT.md`

Guide complet, adossé au code (valeurs par défaut réelles, pas des intentions) :
architecture et ports, configuration de production, lancement des services,
proxy et TLS, métriques et alertes, sauvegardes, vérifications, dépannage,
checklist finale.

### 2. Fichiers fournis dans `deploy/`

| Fichier | Rôle |
|---|---|
| `nginx/rita.conf` | TLS, redirection HTTP, `client_max_body_size`, timeouts 180 s, `X-Forwarded-For`/`X-Real-IP`, `/metrics` réservé à 127.0.0.1 |
| `observabilite/prometheus.yml` | scrape de `/metrics` en transmettant la clé |
| `observabilite/alertes.yml` | 6 alertes : API injoignable, instance sans authentification, 429 en hausse, échecs 401/403, plus de 5 % de 5xx, analyses > 25 s |
| `docker-compose.yml` | SearXNG et Prometheus (images officielles, profil `observabilite`) |
| `systemd/rita-api.service`, `rita-ocr.service` | services durcis (`ProtectSystem`, `ReadWritePaths`, `NoNewPrivileges`) |

### 3. Trois points qui cassent un déploiement quand on les ignore

- **`X-Forwarded-For` manquant** : la limitation de débit voit l'IP du proxy et
  tous les clients partagent un seul quota de 60/min. Documenté côté Nginx.
- **Scrape Prometheus** : Prometheus ne sait pas envoyer d'en-tête personnalisé
  en scrape, donc pas de `X-API-Key`. La clé passe en paramètre
  (`params.api_key`), ce que l'authentification accepte déjà ; `/metrics` reste
  donc interdit à l'extérieur par Nginx. Un test verrouille l'acceptation de la
  clé en paramètre, sans quoi toute la chaîne de métriques serait muette en
  production.
- **`.env` puis `.env.local` (override)** : les secrets doivent aller dans
  `.env.local`, qui écrase `.env` — piège classique quand on modifie le mauvais
  fichier.

## ⚠️ Points à connaître

- **L'API et l'OCR ne sont pas conteneurisés.** Modèles lourds (Florence CPU,
  PaddleOCR en Python 3.12, embeddings) : une image unique ferait plusieurs
  gigaoctets, à reconstruire à chaque mise à jour. Le compose ne contient que
  les services dont l'image officielle suffit ; le guide explique les deux
  options (systemd, NSSM).
- **Validation** : les YAML sont validés (`PyYAML`) et le compose l'est par
  `docker compose config` (profils inclus). `nginx` et `promtool` ne sont pas
  installés sur ce poste, mais les fichiers ont été validés par leurs outils
  officiels dans leurs images Docker (V3.10.11) : `nginx -t` sur `rita.conf`
  (nginx 1.31.11) et `promtool check config` sur `prometheus.yml`
  (promtool 3.17.0, 6 règles lues). Reste à refaire le test sur la machine
  cible après remplacement des marqueurs (`server_name`, chemins de
  certificats).
- Les valeurs de `server_name`, chemins de certificats et clé de scrape sont des
  marqueurs à remplacer (`rita.example.com`, `REMPLACER-PAR-RITA_API_KEY`).

## 🧪 Tests

`python -m pytest tests sources_tarifaires/tests` → **149 passed** (au
moment de la rédaction : 147 passed, 2 xfailed ; les deux cas du banc de
classement ont été corrigés en V3.10.9).
