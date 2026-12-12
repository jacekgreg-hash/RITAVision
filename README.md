# RITA Vision V2.14.0 — moteurs interchangeables (Florence/PaddleOCR ou Mistral en API)

## Pipeline

PHOTO → vision (légende : Florence-2 local **ou** Mistral en API) ‖ OCR (PaddleOCR local **ou** Mistral OCR)
→ enrichissement déterministe (marque, catégorie, couleurs, caractéristiques) → candidats catalogue
→ SearXNG → extraction déterministe → LLM texte uniquement si nécessaire → fusion Python
→ décision conservatrice.

La vision décrit, l'OCR lit : ce sont des **preuves**. Ni l'un ni l'autre ne confirme seul
un modèle ou une référence. Rien dans cette chaîne n'est encore un classement tarifaire.

## Moteurs interchangeables (V2.14 — §4 du cahier des charges)

Chaque moteur bascule par variable d'environnement, sans toucher au code :

| Moteur | Variable | Local (défaut, gratuit) | API Mistral |
|---|---|---|---|
| Vision | `VISION_ENGINE=florence\|mistral` | Florence-2-base (CPU) | modèle vision (légende FR) |
| OCR | `OCR_ENGINE=paddle\|mistral` | service PaddleOCR (port 8010) | Mistral OCR |
| LLM texte | `TEXT_LLM_PROVIDER=ollama\|mistral` | Ollama `qwen3:0.6b` | Mistral (JSON forcé) |

Les appels API nécessitent `MISTRAL_API_KEY=` dans `.env` (jamais commité).
Vérifier les conditions de La Plateforme (rétention, réutilisation, localisation)
avant d'y envoyer des photos de clients (§9.1 du cahier des charges général).

## Sources tarifaires (V3.10 — preuves de classement)

La couche `sources_tarifaires/` fournit des preuves de classement pondérées par
leur poids juridique (TARIC/EUR-Lex = 1, EBTI = 3, web = 6) et les expose à la
fusion de preuves via `/api/v1/sources-tarifaires/preuves` et le paramètre
`date_operation` de `/api/v1/analysis`.

Les positions candidates ne sont pas calculées par la couche : elles viennent de
la recherche par désignation du moteur tarifaire (`server/tariff/search.py`, seule
implémentation du scoring). Le mapping objet -> chapitre ne fixe que le champ
exploré ; l'ordre des codes dans ce champ vient du même scoring
(`rechercher_dans`).

Un garde-fou de profondeur (`server/tariff/profondeur.py`) empêche de proposer un
code dont la fraction terminale repose sur un critère que la photo ne porte pas
— origine (« du Sri Lanka ou de la Tunisie »), destination (« destinés à des
aéronefs civils »), procédé (« faits à la main »), matière, ou aucune attestation
du tout. La proposition est alors ramenée au générique de la sous-position ou à
la position, avec les subdivisions rencontrées sous `subdivisions` et une
question par critère à trancher. La base des sources contrôle ensuite que chaque code
proposé existe et est applicable à la date d'opération, et apporte ce que le
moteur ignore : notes explicatives datées, RTC et mesures.

Sa base (`data/sources_tarifaires.sqlite`, générée, ignorée par git) se remplit
**hors ligne** depuis l'extraction TARIC déjà présente dans `data/tariff/` :

```
python -m sources_tarifaires.import_sources depuis-tarif
```

L'import est idempotent (~30 s, sans réseau) et couvre : nomenclature
déclarable (16 725 codes), notes explicatives NENC (2 380 textes reliés aux
codes), RTC/EBTI valides (19 000 avis), droit de pays tiers ERGA OMNES
(6 600 mesures). Trois écarts avec la source sont assumés et documentés dans
`sources_tarifaires/import_tarif_local.py` : les positions SH4 manquantes sont
créées depuis la désignation officielle fournie pour chaque code, la
nomenclature n'est pas datée par code (applicable depuis toujours), et seules
les mesures ERGA OMNES sont retenues (le modèle ne porte pas l'origine).

## Démarrage (Windows)

1. Dépendances de l'API (Python 3.14 ou autre) :
  `python -m pip install -r requirements.txt -r requirements_florence.txt`
2. Dépendances OCR, une fois, avec Python 3.12 :
  `%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe -m pip install -r requirements_paddle.txt`
3. Copier `.env.example` vers `.env` et l'adapter.
4. Lancer `run_all.bat` (si Python 3.12 est ailleurs : `set PY312=C:\chemin\python.exe` avant).
5. API : http://127.0.0.1:8000/docs — santé OCR : http://127.0.0.1:8010/health

Attendre « Ready » de PaddleOCR avant la première analyse. Au démarrage, l'API précharge
Florence (désactivable avec `RITA_PRELOAD=0`, inutile si `VISION_ENGINE=mistral`).

## Tests

`python -m pip install -r requirements-dev.txt` puis `python -m pytest tests` (tests
unitaires sans réseau, sans Florence ni PaddleOCR). Les scripts de test manuels
(s serveur requis, images de test) sont dans `tests/manual/` — voir
`tests/manual/README.md` ; ex. `tests/manual/test_v213_florence.py` pour la légende
Florence, `tests/manual/test_api.py` pour le test de bout en bout.

## Budget de temps et coûts (V2.14 — §22)

* `EXTERNAL_DEADLINE_S` : budget global de la recherche externe (défaut 20 s) ; les
  images au-delà sont sautées et comptées dans `meta.nb_images_non_evaluees`.
* `meta.suivi_couts` : comptage des appels par analyse (vision, OCR, requêtes web,
  images, LLM) — base du coût par dossier exigé par le cahier des charges.

## Changements V2.14.0

Voir `CHANGELOG_V2_14_0.md` (et `CHANGELOG_V2_13_7.md` pour la version précédente).

## Notes

* Le modèle texte par défaut est `TEXT_MODEL=qwen3:0.6b` (voir `.env.example`).
* Le service OCR reçoit l'image brute en `application/octet-stream`.
* Avant toute exposition hors poste local : durcir `visual_web.py` (rebinding DNS),
  authentification, limitation de débit, politique de conservation (RGPD).

## Sécurité (avant toute exposition hors poste local)

Déjà en place : anti-SSRF (`visual_web.py` : résolution DNS + connexion épinglée
sur IP, rejet des IP privées/loopback — bloque le DNS rebinding), rate limiting
par clé API validée (`RITA_RATE_LIMIT_API_KEY`, défaut 600/min) et par IP
(`RITA_RATE_LIMIT`, défaut 60/min) avec en-têtes `X-RateLimit-*` et
`X-RateLimit-Scope`, validation upload (taille 15 Mo max,
vérification image), en-têtes de sécurité HTTP sur chaque réponse
(`X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`,
`Content-Security-Policy: default-src 'none'`, `Permissions-Policy`, HSTS en HTTPS),
garde-fou au démarrage si l'API écoute hors localhost sans auth, `.env*` jamais
commités, métriques Prometheus sur `/metrics` (compteurs, durées et posture de
sécurité — sans dépendance supplémentaire, désactivables par `RITA_METRICS=0`,
non publiques quand l'authentification est active).

Le déploiement pas à pas (services, Nginx/TLS, Prometheus, sauvegardes,
checklist) est décrit dans **`docs/DEPLOIEMENT.md`**, avec les fichiers prêts à
adapter dans `deploy/`.

**Pour la production**, dans `.env.local` :
```
RITA_API_AUTH_ENABLED=1
RITA_API_KEY=<clé forte aléatoire>
```
Puis tester : `/api/v1/health` reste public (200), `/api/v1/analysis` renvoie
401 sans clé, 403 avec une mauvaise clé, 200 avec `X-API-Key: <clé>`.
Activer aussi `RITA_LOG_ACCESS=1` pour le journal d'accès. Servir derrière un
reverse proxy TLS (HSTS alors actif).

## Feuille de route (cahier des charges — à venir)

* **Marques EUTM via l'API officielle EUIPO** (à faire plus tard) : compléter
  `data/brands_deposited.json` (50 000 marques INPI actuellement) avec les marques
  de l'UE via l'API « Trademark search » de https://dev.euipo.europa.eu
  (inscription + vérification d'identité requises ; OAuth2 client credentials).
  Mode déjà implémenté : `EUIPO_CLIENT_ID=... EUIPO_CLIENT_SECRET=... python
  tools/import_brands.py --fetch`. Le bulk data.europa.eu est écarté (dataset
  figé au 2020-01-21, liens de téléchargement cassés côté serveur).
  TMview n'a pas d'API officielle. Ne stocker que les libellés (RGPD).
