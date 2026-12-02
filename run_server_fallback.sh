#!/bin/bash
# Script pour lancer le serveur RITA Vision avec MISTRAL_API_KEY vide
# Cela force le fallback vers Florence/PaddleOCR

# Désactiver la clé Mistral pour forcer le fallback
unset MISTRAL_API_KEY

# Exporter les variables nécessaires
export VISION_ENGINE=mistral
export OCR_ENGINE=mistral
export RITA_API_AUTH_ENABLED=0
export RITA_DB_PATH=data/rita.sqlite

# Changer de répertoire
cd /c/Users/jacek/Downloads/RITA_Vision_V3_MISTRAL/RITA_Vision_V3_MISTRAL

# Activer l'environnement virtuel
source venv/bin/activate

# Lancer Uvicorn
echo "Démarrage du serveur RITA Vision avec fallback activé..."
echo "URL: http://0.0.0.0:8000"
echo "MISTRAL_API_KEY est vide -> Fallback vers Florence/PaddleOCR"
echo "Appuie sur Ctrl+C pour arrêter"
echo ""

uvicorn server.main:app --reload --host 0.0.0.0 --port 8000
