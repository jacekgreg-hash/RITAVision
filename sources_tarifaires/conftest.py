import sys
from pathlib import Path

# Permet `import sources_tarifaires...` depuis les tests du dossier
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
