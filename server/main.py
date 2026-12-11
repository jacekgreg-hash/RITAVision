import logging
import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
load_dotenv()  # Charge .env
load_dotenv('.env.local', override=True)  # Charge .env.local et écrase les valeurs de .env
from server.api.routes import router, APP_VERSION

logger = logging.getLogger('rita')


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Garde-fou exposition réseau : détecter le --host d'écoute et avertir si
    # l'API tourne sans authentification ailleurs que sur localhost.
    host = '127.0.0.1'
    if '--host' in sys.argv:
        host = sys.argv[sys.argv.index('--host') + 1]
    from server.security.auth import AUTH_ENABLED
    if not AUTH_ENABLED:
        if host in ('127.0.0.1', 'localhost', '::1'):
            logger.warning("API sans authentification (RITA_API_AUTH_ENABLED=0) — acceptable en local, ne PAS exposer sur le réseau.")
        else:
            logger.critical("ATTENTION : API exposée sur %s SANS authentification. Avant toute mise en production : RITA_API_AUTH_ENABLED=1 et RITA_API_KEY=<clé forte>.", host)
    # Précharge Florence au démarrage (sinon la 1re analyse paie le chargement du modèle).
    # RITA_PRELOAD=0 pour désactiver ; un échec n'empêche pas l'API de démarrer.
    # V2.14 : le préchargement ne concerne que le moteur local — inutile si
    # VISION_ENGINE=mistral (aucun modèle à charger, l'appel se fera à la demande).
    if os.getenv('RITA_PRELOAD', '1') != '0' and os.getenv('VISION_ENGINE', 'mistral') != 'mistral':
        try:
            from server.vision.florence import load_model
            load_model()
        except Exception:
            logger.warning('Préchargement de Florence impossible : chargement à la première analyse.', exc_info=True)
    # V3.9.8 : préchargement du modèle sémantique (embeddings positions HS4) —
    # sinon la première analyse paie ~5-10 s de chargement. Sans le cache
    # d'index (sem_positions.npz), il est construit ici si AUTOBUILD=1.
    if os.getenv('RITA_PRELOAD', '1') != '0' and os.getenv('RITA_SEMANTIC', '1').lower() not in ('0', 'false', 'no'):
        try:
            from server.tariff.semantic import build_index, _load_index, _load_model
            build_index()
            if _load_index() is not None:
                _load_model()
        except Exception:
            logger.warning('Préchargement sémantique impossible : chargement à la première analyse.', exc_info=True)
    yield


app = FastAPI(title='RITA Vision API', version=APP_VERSION + '-moteurs-interchangeables', lifespan=lifespan)

# Configurer CORS pour permettre les requêtes depuis Flutter Web.
# allow_origins=["*"] avec allow_credentials=False : compatible avec l'auth
# par clé API (header X-API-Key, pas de cookies). Si l'auth passait un jour
# par cookies, il faudrait restreindre allow_origins.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ajouter les middlewares de sécurité
# Pour FastAPI, les middlewares doivent être ajoutés avant include_router
# et doivent suivre la signature Starlette : __call__(self, request, call_next)
from server.security.rate_limit import RateLimitMiddleware
from server.security.auth import AUTH_ENABLED
from server.security.auth_middleware import AuthMiddleware
from server.security.logging import AccessLogMiddleware
from server.security.middleware import SecurityHeadersMiddleware
from server.security.metrics import MetricsMiddleware, metrics_actives, reponse_metrics

# Utiliser app.middleware('http') pour ajouter des middlewares simples
# Ordre : métriques -> headers de sécurité -> rate_limit -> auth -> logging
# (le premier ajouté est le plus externe). Les métriques sont les plus
# extérieures pour compter aussi les 429 et les 401/403 produits en amont.
app.middleware('http')(MetricsMiddleware())
app.middleware('http')(SecurityHeadersMiddleware())
app.middleware('http')(RateLimitMiddleware())
if AUTH_ENABLED:
    app.middleware('http')(AuthMiddleware())
app.middleware('http')(AccessLogMiddleware())

app.include_router(router)


# V3.10.6 : métriques Prometheus pour l'exploitation (rate limiting, durées,
# posture de sécurité). Non public : quand l'authentification est active, le
# scrape doit fournir X-API-Key comme n'importe quel autre endpoint.
@app.get('/metrics', include_in_schema=False)
def metrics():
    if not metrics_actives():
        raise HTTPException(status_code=404, detail='Métriques désactivées (RITA_METRICS=0).')
    return reponse_metrics()
