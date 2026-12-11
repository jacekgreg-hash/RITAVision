"""Index sémantique LOCAL des positions HS4 (phase 3 de la recherche tarifaire).

Complète la recherche lexicale : une requête (« bouteille en plastique avec
bouchon ») est embeddée avec un modèle multilingue local et comparée aux
positions HS4 de la nomenclature officielle. Les candidats dont la position
est sémantiquement proche reçoivent un bonus — résout les ambiguïtés que les
mots-clés seuls ne tranchent pas (bouteille plastique 3923 vs verre 7010,
souris ordinateur 8471 vs jouet, poêle à frire 7323 vs appareil de cuisson...).

100 % local/offline après téléchargement initial du modèle. Optionnel :
aucune dépendance bloquante si le cache ou le modèle est absent.

Cache : data/tariff/sem_positions.npz (positions uniques + matrice d'embeddings).
Rebuild : python -m server.tariff.semantic --build
"""
import os
from pathlib import Path

import numpy as np

_BASE = Path(__file__).resolve().parents[2] / 'data' / 'tariff'
_CACHE = _BASE / 'sem_positions.npz'
_MODEL = os.getenv('RITA_SEMANTIC_MODEL', 'paraphrase-multilingual-MiniLM-L12-v2')
_ENABLED = os.getenv('RITA_SEMANTIC', '1').lower() not in ('0', 'false', 'no')
SEM_WEIGHT = float(os.getenv('RITA_SEMANTIC_WEIGHT', '100.0'))  # poids du bonus sémantique (score final = lexical + 100*similarité)
SEM_TOPK = int(os.getenv('RITA_SEMANTIC_TOPK', '40'))          # nb de positions retenues
SEM_MIN_SIM = float(os.getenv('RITA_SEMANTIC_MIN_SIM', '0.45'))  # seuil de similarité cosinus
# Apport maximal du sémantique, en fraction du meilleur score lexical. Le
# rerank doit DÉPARTAGER des candidats proches, pas renverser un écart lexical :
# sur « lunettes de soleil », la position « Montures de lunettes » obtenait 0,73
# de similarité contre 0,41 pour « Lunettes (...) », soit +7 points qui
# faisaient passer les montures devant les lunettes elles-mêmes.
BANDE_SEMANTIQUE = 0.05

_state: dict = {}


def _load_model():
    from sentence_transformers import SentenceTransformer
    if 'model' not in _state:
        _state['model'] = SentenceTransformer(_MODEL)
    return _state['model']


def build_index(force: bool = False) -> int:
    """Vectorise les positions HS4 uniques de la nomenclature et met en cache."""
    if _CACHE.exists() and not force:
        return -1
    from server.tariff.search import _index
    codes, _, _ = _index()
    positions = sorted({c.get('position') or '' for c in codes if c.get('position')})
    model = _load_model()
    mat = model.encode(positions, batch_size=64, show_progress_bar=False,
                       normalize_embeddings=True)
    _BASE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(_CACHE, positions=np.array(positions),
                        matrix=mat.astype('float32'))
    _state.pop('index', None)
    return len(positions)


def _load_index():
    if 'index' in _state:
        return _state['index']
    if not _CACHE.exists():
        if os.getenv('RITA_SEMANTIC_AUTOBUILD', '1').lower() in ('1', 'true', 'yes'):
            build_index()
        else:
            return None
    if not _CACHE.exists():
        return None
    d = np.load(_CACHE, allow_pickle=False)
    _state['index'] = (list(d['positions']), d['matrix'])
    return _state['index']


def top_positions(query: str, k: int = SEM_TOPK) -> list[tuple[str, float]]:
    """Positions HS4 les plus proches sémantiquement de la requête."""
    query = str(query or '').strip()
    if not _ENABLED or not query:
        return []
    try:
        idx = _load_index()
        if idx is None:
            return []
        positions, mat = idx
        q = _load_model().encode([query], normalize_embeddings=True)[0]
        sims = mat @ q
        order = np.argsort(-sims)[:k]
        return [(positions[i], float(sims[i])) for i in order]
    except Exception:
        return []  # sémantique optionnel : jamais bloquant


def rerank_semantique(textes: list[str], codes: list[dict], scores: dict,
                      top_m: int = 15) -> dict:
    """RERANK sémantique : ne réordonne que les `top_m` meilleurs candidats
    LEXICAUX (jamais de candidat purement sémantique) par similarité cosinus
    entre la requête et leur position HS4. Le lexical garde la main ; le
    sémantique départage les ambiguïtés (bouteille plastique vs verre...).

    Retourne un dict {index: {'score', 'raisons'}} re-scoré.
    """
    if not _ENABLED or not textes or not scores:
        return scores
    brut = next((str(t) for t in reversed(textes) if t and str(t) != '[]'), '')
    query = ' '.join([str(textes[0] or ''), brut]).strip()[:500]
    if not query:
        return scores
    try:
        idx = _load_index()
        if idx is None:
            return scores
        positions, mat = idx
        if 'pos_row' not in _state:
            _state['pos_row'] = {p: r for r, p in enumerate(positions)}
        pos_row = _state['pos_row']
        q = _load_model().encode([query], normalize_embeddings=True)[0]
        # top lexical
        top = sorted(scores.items(), key=lambda kv: -kv[1]['score'])[:top_m]
        # Plafond de l'apport sémantique : une fraction du meilleur score lexical.
        plafond = BANDE_SEMANTIQUE * max((s['score'] for s in scores.values()), default=0.0)
        out = dict(scores)
        for i, s in top:
            p = codes[i].get('position') or ''
            r = pos_row.get(p)
            if r is None:
                continue
            sim = float(mat[r] @ q)
            if sim >= SEM_MIN_SIM:
                t = out.setdefault(i, {'score': 0.0, 'raisons': set()})
                # Apport borné : réordonne les candidats proches, ne domine pas.
                t['score'] += min(SEM_WEIGHT * 0.1 * sim, plafond)
                t['raisons'].add(f'similarité sémantique position « {p[:60]} » ({sim:.2f})')
        return out
    except Exception:
        return scores  # sémantique optionnel : jamais bloquant


if __name__ == '__main__':
    import sys
    n = build_index(force='--build' in sys.argv)
    print(f'index sémantique : {n} positions vectorisées -> {_CACHE}')
