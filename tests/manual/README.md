# Tests manuels (ad hoc)

Scripts de test déplacés depuis la racine du dépôt. **Ils ne sont pas collectés
par pytest** (`collect_ignore` dans `../conftest.py`) car ils ont des effets de
bord à l'import (appels HTTP vers `127.0.0.1:8000`, lecture d'images, etc.).

## Utilisation

Lancer depuis la **racine du dépôt** (les chemins relatifs `data/...` dépendent
du répertoire courant) avec le venv actif :

```bash
venv/Scripts/python.exe tests/manual/test_api.py data/test_images/mon_image.jpg
venv/Scripts/python.exe tests/manual/test_v28.py
# lot de 20 images (appelle directement les moteurs vision/OCR, sans serveur)
venv/Scripts/python.exe tests/manual/test_20images.py
```

Le serveur de dev doit tourner pour les scripts qui appellent l'API :

```bash
venv/Scripts/python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```
