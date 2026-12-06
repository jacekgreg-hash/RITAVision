"""Configuration de la couche sources_tarifaires (variables d'environnement)."""
import os

from dotenv import load_dotenv

load_dotenv()
load_dotenv('.env.local', override=True)

# Chemin de la base SQLite des sources tarifaires
SOURCES_DB_PATH = os.getenv('RITA_SOURCES_DB_PATH', 'data/sources_tarifaires.sqlite')

# URL de l'API EBTI (avis de classement) — surchargeable pour tests/maquette
EBTI_API_URL = os.getenv(
    'RITA_EBTI_API_URL',
    'https://taxation-customs.ec.europa.eu/ebti/api/v1/search',
)

# Délai d'appel à l'API EBTI (secondes)
EBTI_API_TIMEOUT_S = float(os.getenv('RITA_EBTI_API_TIMEOUT_S', '15'))
