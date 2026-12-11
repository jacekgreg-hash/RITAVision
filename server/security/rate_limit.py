"""Limitation de débit (rate limiting) pour RITA Vision (§9.1 du cahier des charges).

Implémentation simple et légère (stdlib uniquement), par **clé API validée** et
à défaut par **IP** :

- `RITA_RATE_LIMIT_API_KEY` : requêtes par minute et par clé API (défaut 600) ;
- `RITA_RATE_LIMIT` : requêtes par minute et par IP (défaut 60), utilisé quand
  l'authentification est désactivée ou quand la requête n'apporte pas de clé
  valide ;
- fenêtre glissante de 60 s ; liste blanche /health, /docs, /metrics ;
- refus en HTTP 429 avec `Retry-After`, et en-têtes `X-RateLimit-*`.

Le quota n'est accordé à une clé que si elle correspond à `RITA_API_KEY` et que
l'authentification est activée : sans cette règle, un client obtiendrait un
quota neuf à chaque clé inventée. La clé n'est jamais conservée en clair en
mémoire (empreinte SHA-256 tronquée) ni exposée dans les métriques.

Un plafond à 0 désactive la limitation correspondante (cf. `.env.example`).
"""
import hashlib
import hmac
import os
import time
from collections import defaultdict
from threading import Lock

from fastapi import Request, status
from fastapi.responses import JSONResponse

from server.security.auth import AUTH_ENABLED, EXPECTED_API_KEY

# Configuration
RATE_LIMIT = int(os.getenv('RITA_RATE_LIMIT', '60'))             # par IP
RATE_LIMIT_CLE = int(os.getenv('RITA_RATE_LIMIT_API_KEY', '600'))  # par clé API
RATE_WINDOW = 60  # secondes

# Stockage : {identité: [timestamps des requêtes dans la fenêtre]}
_requests: dict[str, list[float]] = defaultdict(list)
_lock = Lock()

# Refus par type d'identité (« cle » / « ip ») — exposé dans /metrics.
_rejets: dict[str, int] = defaultdict(int)

# Endpoints exclus (pas de rate limiting)
EXCLUDED_PATHS = {'/health', '/api/v1/health', '/docs', '/openapi.json', '/metrics'}


def is_excluded(path: str) -> bool:
    """Vérifie si le chemin est exclu du rate limiting."""
    return any(path.startswith(excluded) for excluded in EXCLUDED_PATHS)


def ip_client(request: Request) -> str:
    """IP du client, en tenant compte des proxys (X-Forwarded-For, X-Real-IP)."""
    forwarded_for = request.headers.get('X-Forwarded-For')
    if forwarded_for:
        return forwarded_for.split(',')[0].strip()
    real_ip = request.headers.get('X-Real-IP')
    if real_ip:
        return real_ip.strip()
    client = request.client
    return client.host if client else 'unknown'


def cle_valide(cle: str | None) -> bool:
    """La clé fournie est-elle la clé attendue (comparaison à temps constant) ?"""
    return bool(cle) and bool(EXPECTED_API_KEY) and hmac.compare_digest(str(cle), EXPECTED_API_KEY)


def identite(request: Request) -> tuple[str, int, str]:
    """Identité de quota, plafond applicable et type d'identité.

    La clé n'entre en jeu que si l'authentification est active et que la clé est
    valide ; sinon tout retombe sur l'IP, ce qui empêche de contourner la limite
    en changeant de clé. L'empreinte sert de clé de stockage : la clé elle-même
    n'est jamais gardée en mémoire.
    """
    cle = request.headers.get('X-API-Key') or request.query_params.get('api_key')
    if AUTH_ENABLED and cle_valide(cle):
        empreinte = hashlib.sha256(str(cle).encode('utf-8')).hexdigest()[:16]
        return f'cle:{empreinte}', RATE_LIMIT_CLE, 'cle'
    return f'ip:{ip_client(request)}', RATE_LIMIT, 'ip'


def _cleanup_old_requests(identite_: str, now: float) -> None:
    """Nettoie les timestamps trop anciens (appelé avec verrou déjà acquis)."""
    _requests[identite_] = [t for t in _requests[identite_] if now - t < RATE_WINDOW]


def get_remaining_requests(identite_: str, limite: int | None = None) -> int:
    """Nombre de requêtes restantes dans la fenêtre pour cette identité."""
    plafond = RATE_LIMIT_CLE if limite is None and identite_.startswith('cle:') else (
        RATE_LIMIT if limite is None else limite)
    with _lock:
        now = time.time()
        _cleanup_old_requests(identite_, now)
        return max(0, plafond - len(_requests[identite_]))


def record_request(identite_: str, limite: int, genre: str = 'ip') -> bool:
    """Enregistre une requête. True si autorisée, False si le plafond est atteint.

    `limite <= 0` désactive la limitation (documenté dans `.env.example`).
    """
    if limite <= 0:
        return True
    now = time.time()
    with _lock:
        _cleanup_old_requests(identite_, now)
        if len(_requests[identite_]) >= limite:
            _rejets[genre] += 1
            return False
        _requests[identite_].append(now)
        return True


def get_retry_after(identite_: str) -> int:
    """Secondes à attendre avant que la plus ancienne requête sorte de la fenêtre."""
    with _lock:
        if not _requests[identite_]:
            return 0
        maintenant = time.time()
        ecoule = maintenant - min(_requests[identite_])
        if ecoule >= RATE_WINDOW:
            return 0
        return int(RATE_WINDOW - ecoule) + 1


def get_rejets() -> dict[str, int]:
    """Nombre de refus 429 par type d'identité (pour /metrics)."""
    with _lock:
        return {'cle': _rejets['cle'], 'ip': _rejets['ip']}


def reinitialiser() -> None:
    """Vide le stockage (isole les tests)."""
    with _lock:
        _requests.clear()
        _rejets.clear()


class RateLimitMiddleware:
    """Middleware de limitation : par clé API validée, sinon par IP.

    Compatible avec FastAPI : `app.middleware('http')(RateLimitMiddleware())`
    ou `app.add_middleware(RateLimitMiddleware)`.
    """

    def __init__(self, app=None):
        # Pour compatibilité avec app.add_middleware()
        pass

    async def __call__(self, request: Request, call_next):
        if is_excluded(request.url.path):
            return await call_next(request)

        ident, limite, genre = identite(request)

        if not record_request(ident, limite, genre):
            retry_after = get_retry_after(ident)
            portee = 'clé API' if genre == 'cle' else 'IP'
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    'detail': f'Trop de requêtes. Limite : {limite} requêtes/minute par {portee}.',
                    'retry_after': retry_after,
                },
                headers={'Retry-After': str(retry_after), 'X-RateLimit-Scope': genre},
            )

        response = await call_next(request)

        if limite > 0:
            response.headers['X-RateLimit-Limit'] = str(limite)
            response.headers['X-RateLimit-Remaining'] = str(get_remaining_requests(ident, limite))
            response.headers['X-RateLimit-Reset'] = str(get_retry_after(ident))
            response.headers['X-RateLimit-Scope'] = genre
        return response


def get_rate_limit_status() -> dict:
    """Statut du rate limiting (pour /health)."""
    return {
        'rate_limit_enabled': RATE_LIMIT > 0 or RATE_LIMIT_CLE > 0,
        'limit': RATE_LIMIT,
        'limit_per_ip': RATE_LIMIT,
        'limit_per_api_key': RATE_LIMIT_CLE,
        'window_seconds': RATE_WINDOW,
    }
