# Déploiement de RITA Vision

Ce guide couvre la mise en service réelle : services, proxy, métriques,
sauvegardes et vérifications. Il s'appuie sur les fichiers du dossier
`deploy/`. Les valeurs par défaut citées sont celles du code, pas des
souhaits.

## 1. Architecture et ports

| Composant | Port | Écoute | Rôle |
|---|---|---|---|
| API (`server.main:app`) | 8000 | `127.0.0.1` | `/api/v1/analysis`, `/health`, `/metrics` |
| Service OCR (`tools/paddle_ocr_service.py`) | 8010 | `127.0.0.1` | PaddleOCR, **Python 3.12** |
| SearXNG | 8080 | `127.0.0.1` | recherche web (`SEARXNG_URL`) |
| Ollama (facultatif) | 11434 | `127.0.0.1` | extraction par LLM local (`OLLAMA_TEXT_URL`) |
| Prometheus | 9090 | `127.0.0.1` | scrape de `/metrics` |

L'API charge en mémoire Florence (si `VISION_ENGINE=florence`), les embeddings
sémantiques et l'index de la nomenclature : prévoir **4 Go de RAM** au minimum
et un premier démarrage de plusieurs dizaines de secondes. Les photos ne sont
jamais conservées sur disque (§25 du cahier des charges) ; ce qui est stocké,
c'est le résultat d'analyse dans `data/rita.sqlite`.

## 2. Configuration de production

Copier `.env.example` vers `.env.local` (ignoré par git) et renseigner :

```
RITA_API_AUTH_ENABLED=1
RITA_API_KEY=<openssl rand -hex 32>
RITA_RATE_LIMIT=60                 # par IP (sans clé valide)
RITA_RATE_LIMIT_API_KEY=600        # par clé API validée
RITA_METRICS=1
RITA_LOG_ACCESS=1
RITA_LOG_REQUEST_BODY=0            # jamais 1 avec des données clients (RGPD)
RITA_DB_PATH=data/rita.sqlite
```

Points à ne pas manquer :

- **Sans `RITA_API_AUTH_ENABLED=1`, l'API est ouverte** : l'application le crie
  au démarrage si elle n'écoute pas sur `localhost` (`logger.critical`), et
  `/metrics` expose `rita_authentification_active 0` — c'est l'alerte
  `RitaSansAuthentification`.
- `.env` est chargé puis **`.env.local` écrase** ses valeurs : c'est le fichier
  à utiliser pour les secrets de la machine. Vérifier qu'il est bien en
  `chmod 600`.
- La clé API peut être passée en `?api_key=`, mais elle finit alors dans les
  journaux du proxy : préférer l'en-tête `X-API-Key`.

## 3. Lancer les services

### Linux (systemd)

```
sudo useradd --system --home /opt/rita rita
sudo chown -R rita:rita /opt/rita
sudo cp deploy/systemd/rita-api.service deploy/systemd/rita-ocr.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now rita-ocr.service rita-api.service
journalctl -u rita-api -f
```

Les deux unités (fournies) supposent `/opt/rita` avec deux environnements :
`venv` (API, Python ≥ 3.13) et `venv312` (PaddleOCR, Python 3.12).

### Windows (NSSM)

```
nssm install RITA-OCR  C:\RITA\venv312\Scripts\python.exe tools\paddle_ocr_service.py
nssm set RITA-OCR  AppDirectory C:\RITA
nssm install RITA-API  C:\RITA\venv\Scripts\python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8000
nssm set RITA-API  AppDirectory C:\RITA
nssm set RITA-API  AppStdout C:\RITA\data\logs\api.log
nssm start RITA-OCR
nssm start RITA-API
```

`run_all.bat` reste le moyen le plus simple en poste de travail : il lance les
deux processus dans des consoles séparées.

### Services annexes (Docker)

```
docker compose -f deploy/docker-compose.yml up -d
docker compose -f deploy/docker-compose.yml --profile observabilite up -d
```

L'API et l'OCR ne sont **pas** conteneurisés : modèles lourds, Python 3.12 pour
Paddle, image de plusieurs gigaoctets à reconstruire à chaque mise à jour. Le
fichier compose ne contient que SearXNG et Prometheus (images officielles).

## 4. Reverse proxy et TLS

`deploy/nginx/rita.conf` fournit un serveur TLS complet. À adapter :
`server_name`, chemins de certificats, adresse de l'API. Le fichier est validé
par `nginx -t` (nginx 1.31.11, certificats auto-signés) : le test passe, mais
il ne dispense pas de le refaire après vos remplacements.

```
sudo cp deploy/nginx/rita.conf /etc/nginx/sites-available/rita
sudo ln -s /etc/nginx/sites-available/rita /etc/nginx/sites-enabled/
sudo certbot --nginx -d rita.example.com
sudo nginx -t && sudo systemctl reload nginx
```

Trois réglages comptent plus que les autres :

- `client_max_body_size 15m` : l'API refuse au-delà (`MAX_UPLOAD_MB`, 15 Mo
  par défaut) — aligner les deux valeurs ;
- `proxy_read_timeout 180s` : une analyse enchaîne vision, OCR et recherche
  externe bornée (20 s par défaut) ;
- `X-Forwarded-For` **et** `X-Real-IP` : sans eux, la limitation de débit voit
  l'IP du proxy et tous les clients partagent un seul quota de 60/min.

`/metrics` est restreint à `127.0.0.1` dans la configuration fournie : il ne
doit jamais être exposé, même protégé par clé.

## 5. Métriques et alertes

`/metrics` expose (V3.10.6) : `rita_requetes_total{method,path,status}`,
`rita_duree_requete_secondes_sum|_count{path}`, `rita_uptime_secondes`,
`rita_authentification_active`, `rita_journalisation_acces_active`,
`rita_limite_debit_par_minute{portee}` et `rita_limites_atteintes_total{identite}`.

L'étiquette `path` porte le **gabarit** de route (`/api/v1/analysis`), jamais
l'URL brute : le nombre de séries est borné par le nombre de routes.

```
docker compose -f deploy/docker-compose.yml --profile observabilite up -d
# Prometheus : http://127.0.0.1:9090
```

`deploy/observabilite/prometheus.yml` vise `host.docker.internal:8000` et
transmet la clé en paramètre (`params.api_key`), Prometheus ne sachant pas
envoyer d'en-tête personnalisé en scrape. `deploy/observabilite/alertes.yml`
couvre : API injoignable, **instance sans authentification**, 429 en hausse,
échecs 401/403, plus de 5 % de 5xx, analyses au-delà de 25 s en moyenne.
Les deux fichiers sont validés par `promtool check config` (promtool 3.17.0,
6 règles lues) ; à revérifier après adaptation. Pour rejouer le contrôle sans
installer promtool :

```
cd deploy/observabilite
MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd -W):/etc/prometheus:ro" \
  prom/prometheus:latest promtool check config /etc/prometheus/prometheus.yml
```

## 6. Sauvegardes

| Fichier | Contenu | Stratégie |
|---|---|---|
| `data/rita.sqlite` | historique des analyses | sauvegarde quotidienne (SQLite `VACUUM INTO` ou copie à froid) |
| `data/sources_tarifaires.sqlite` | preuves tarifaires datées | régénérable : `python -m sources_tarifaires.import_sources depuis-tarif` |
| `data/tariff/*` | extraction TARIC | régénérable : `python tools/import_taric.py` |
| `.env.local` | secrets | coffre, jamais dans une sauvegarde non chiffrée |

Exemple de sauvegarde cohérente sans arrêter l'API :

```
sqlite3 data/rita.sqlite "VACUUM INTO 'data/backup/rita-$(date +%F).sqlite'"
```

## 7. Vérifications après déploiement

```
# 1. Santé des deux services
curl -s http://127.0.0.1:8010/health
curl -s http://127.0.0.1:8000/health

# 2. Authentification : 401 sans clé, 200 avec
curl -s -o /dev/null -w '%{http_code}\n' https://rita.example.com/health
curl -s -o /dev/null -w '%{http_code}\n' -H "X-API-Key: $CLE" https://rita.example.com/api/v1/history

# 3. Quota : en-têtes cohérents avec la portée
curl -sI -H "X-API-Key: $CLE" https://rita.example.com/api/v1/history | grep -i ratelimit

# 4. Métriques (localhost) : auth active + 429 comptés
curl -s "http://127.0.0.1:8000/metrics?api_key=$CLE" | grep -E "authentification_active|limites_atteintes"

# 5. Analyse de bout en bout
curl -s -X POST https://rita.example.com/api/v1/analysis \
     -H "X-API-Key: $CLE" -F "image=@photo.jpg" -F "date_operation=$(date +%F)" | head -c 400
```

## 8. Dépannage

| Symptôme | Piste |
|---|---|
| Première analyse très lente, suivantes rapides | modèles chargés à la première requête : `RITA_PRELOAD=1` (défaut) |
| `429` immédiats en série | quota dépassé ; vérifier `X-RateLimit-Scope` (`cle` ou `ip`) et les valeurs `RITA_RATE_LIMIT*` |
| Tous les clients à `429` en même temps | quota appliqué par IP du proxy : `X-Forwarded-For` manquant |
| OCR indisponible | `curl http://127.0.0.1:8010/health`, vérifier l'attente du message `Ready` au démarrage |
| Recherche externe vide | `SEARXNG_URL` joignable et renvoyant du JSON |
| `/metrics` en 404 | `RITA_METRICS=0` dans `.env.local` |

## 9. Checklist de mise en production

- [ ] `RITA_API_AUTH_ENABLED=1` et `RITA_API_KEY` forte (32 octets hex)
- [ ] `.env.local` en `chmod 600`, absent du dépôt
- [ ] TLS actif et redirection HTTP → HTTPS
- [ ] `client_max_body_size` et timeouts du proxy alignés sur l'API
- [ ] `X-Forwarded-For` transmis (sinon quota par IP faussé)
- [ ] `/metrics` restreint à localhost, scrape Prometheus en place
- [ ] alertes `RitaSansAuthentification` et `RitaEchecsAuthentification` actives
- [ ] sauvegarde quotidienne de `data/rita.sqlite` testée (restauration incluse)
- [ ] `RITA_LOG_REQUEST_BODY=0` et politique de conservation validée (RGPD)
- [ ] conditions de La Plateforme Mistral vérifiées si `*_ENGINE=mistral`
