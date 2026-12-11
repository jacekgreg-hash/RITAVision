@echo off
chdir /d C:\Users\jacek\Downloads\RITA_Vision_V3_MISTRAL\RITA_Vision_V3_MISTRAL

rem Supprimer la variable MISTRAL_API_KEY pour forcer le fallback
set MISTRAL_API_KEY=

rem Activer l'environnement virtuel
call venv\Scripts\activate.bat

rem Lancer le serveur
echo Demarrage du serveur RITA Vision avec fallback...
echo URL: http://0.0.0.0:8000
echo MISTRAL_API_KEY est vide - Fallback vers Florence/PaddleOCR
python -m uvicorn server.main:app --reload --host 0.0.0.0 --port 8000
