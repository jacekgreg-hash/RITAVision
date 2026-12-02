import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
load_dotenv()  # Charge .env
load_dotenv('.env.local', override=True)  # Charge .env.local et écrase les valeurs de .env
from server.api.routes import router, APP_VERSION

logger = logging.getLogger('rita')


@asynccontextmanager
async def lifespan(app: FastAPI):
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

# Utiliser app.middleware('http') pour ajouter des middlewares simples
# Ordre : rate_limit -> auth -> logging (le premier ajouté est le plus externe)
app.middleware('http')(RateLimitMiddleware())
if AUTH_ENABLED:
    app.middleware('http')(AuthMiddleware())
app.middleware('http')(AccessLogMiddleware())

app.include_router(router)
