import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / 'tools'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

# tests/manual/ contient des scripts ad hoc (appels API, images de test) :
# ils s'exécutent à la main depuis la racine du dépôt, pas via pytest.
collect_ignore = ['manual']
