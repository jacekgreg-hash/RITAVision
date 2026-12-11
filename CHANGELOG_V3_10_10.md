# V3.10.10 — Ménage du dépôt : mobile versionné, artefacts ignorés

**Date** : 11 décembre 2026

`git status` affichait 19 entrées non suivies, dont l'application mobile
(215 Mo avec son `build/`) et un `CHANGELOG_V3_9_0.md` jamais versionné alors
que ses successeurs l'étaient — la lecture de l'historique en était faussée.

## ✅ Versionné

| Élément | Détail |
|---|---|
| `mobile/` | sources Flutter (24 fichiers, 249 Ko) — `build/` et `.dart_tool/` exclus par le `.gitignore` du projet Flutter |
| `CHANGELOG_V3_9_0.md` | la version manquante dans la série des changelogs |
| `docs/LISEZMOI.txt`, `docs/test_mobile.html`, guide `.odt` | documentation mobile déjà rédigée |
| `run_server_fallback.bat` | pendant Windows de `run_server_fallback.sh`, déjà versionné |
| `tests/manual/test_20images.py` | déplacé depuis `tools/` (c'est un script manuel, pas un outil), documenté dans `tests/manual/README.md` |

318 Ko ajoutés au total, aucun fichier de `build/`.

## 🚫 Ignoré désormais

- artefacts de test à la racine (`/test_*.jpg`, `/test_*.html`, `/test_results_*.json`) ;
- `data/test_pieges*/` (corpus régénérables par `tools/gen_test_pieges*.py`) ;
- `*.bak` (sauvegardes locales de bases et catalogues régénérables) ;
- `data/tariff/sem_positions.npz` (cache de l'index sémantique, régénéré par
  `server/tariff/semantic.py`) ;
- `.flutter-plugins*` (fichiers générés par Flutter) ;
- `docs/RITA_Vision_Mobile_Guide.odt` — export interrompu de 2 octets, la
  référence restant le guide `.md`.

`pubspec.lock` n'est pas versionné, conformément au `.gitignore` du modèle
Flutter (choix du projet, non modifié ici).

## 🧪 Vérifications

- `git status` ne montre plus que les fichiers utiles ;
- aucun chemin `build/` ou `.dart_tool/` dans l'index ;
- `python -m pytest tests sources_tarifaires/tests` → **149 passed** (le script
  déplacé n'est pas collecté : `tests/manual` est exclu de la découverte).
