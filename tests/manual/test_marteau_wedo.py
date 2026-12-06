#!/usr/bin/env python3
"""
Test d'analyse du marteau WEDO avec les moteurs Mistral
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Charger la configuration
load_dotenv()
load_dotenv('.env.local', override=True)

# Chemin de l'image (à adapter si nécessaire)
IMAGE_PATH = Path("data/test_images/marteau_wedo.jpg")

# Vérifier que l'image existe
if not IMAGE_PATH.exists():
    # Essayer un autre chemin
    IMAGE_PATH = Path("marteau_wedo.jpg")
    if not IMAGE_PATH.exists():
        print(f"❌ Image non trouvée : {IMAGE_PATH}")
        print("   Placez l'image du marteau WEDO dans :")
        print("   - data/test_images/marteau_wedo.jpg")
        print("   - ou marteau_wedo.jpg (dossier racine)")
        exit(1)

print(f"🔍 Analyse de : {IMAGE_PATH}")
print("=" * 60)

# Test 1: Vision avec Mistral
print("\n🎨 TEST VISION (mistral-vision)")
print("-" * 60)
try:
    from server.vision.select import analyze as vision_analyze
    result = vision_analyze(IMAGE_PATH)
    print(f"✅ Succès !")
    print(f"   Légende : {result.get('caption_raw', 'N/A')}")
    print(f"   Modèle : {result.get('model', 'N/A')}")
    print(f"   Objet détecté : {result.get('fast', {}).get('objet', 'N/A')}")
    print(f"   Marque : {result.get('fast', {}).get('marque', 'N/A')}")
except Exception as e:
    print(f"❌ Échec : {type(e).__name__}: {e}")

# Test 2: OCR avec Mistral
print("\n📄 TEST OCR (mistral-ocr)")
print("-" * 60)
try:
    from server.ocr.select import ocr_detailed
    ocr_result = ocr_detailed(IMAGE_PATH)
    print(f"✅ Succès !")
    print(f"   Texte extrait : {ocr_result.get('text', [])[:5]}")  # Premier 5 lignes
    print(f"   Temps : {ocr_result.get('time', 'N/A')}s")
    print(f"   Erreur : {ocr_result.get('error', 'Aucune')}")
except Exception as e:
    print(f"❌ Échec : {type(e).__name__}: {e}")

# Test 3: Analyse complète (vision + ocr)
print("\n🔬 ANALYSE COMPLÈTE")
print("-" * 60)
try:
    from server.vision.select import analyze
    full_result = analyze(IMAGE_PATH)
    print(f"✅ Analyse complète terminée !")
    print(f"   Légende : {full_result.get('caption_raw', 'N/A')}")
    print(f"   Texte OCR : {full_result.get('ocr_raw', 'N/A')[:100]}...")
    print(f"   Marque : {full_result.get('fast', {}).get('marque', 'N/A')}")
    print(f"   Objet : {full_result.get('fast', {}).get('objet', 'N/A')}")
except Exception as e:
    print(f"❌ Échec : {type(e).__name__}: {e}")

print("\n" + "=" * 60)
print("✅ Test terminé !")
