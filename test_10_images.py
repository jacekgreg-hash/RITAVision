"""Test de l'API RITA Vision avec 10 images variées."""
import json
import time
from pathlib import Path

import requests

BASE_URL = "http://127.0.0.1:8000/api/v1/analysis"
IMAGES_DIR = Path("data/test_20images")

# Sélection de 10 images variées
images = [
    "marteau.jpg",
    "montre.jpg",
    "smartphone.jpg",
    "casque_audio.jpg",
    "chaussure_sport.jpg",
    "velo.jpg",
    "clavier.jpg",
    "enceinte.jpg",
    "lunettes.jpg",
    "sac.jpg",
]

results = []

for img_name in images:
    img_path = IMAGES_DIR / img_name
    if not img_path.is_file():
        print(f"❌ Image non trouvée : {img_name}")
        continue

    print(f"\n{'='*60}")
    print(f"📷 Analyse de : {img_name}")
    print(f"{'='*60}")

    start = time.time()
    try:
        with img_path.open("rb") as f:
            response = requests.post(
                BASE_URL,
                files={"image": (img_name, f, "image/jpeg")},
                timeout=300,
            )
        elapsed = time.time() - start

        if response.status_code == 200:
            data = response.json()
            produit = data.get("produit", {})
            perception = data.get("perception", {})
            classement = data.get("classement", {})
            decision = data.get("decision_candidat", {})
            timings = data.get("timings", {})

            result = {
                "image": img_name,
                "statut": "OK",
                "temps_total_s": round(elapsed, 2),
                "legende": perception.get("legende", "N/A")[:200],
                "objet": perception.get("objet_legende", "N/A"),
                "marque": produit.get("marque", "N/A"),
                "categorie": produit.get("categorie", "N/A"),
                "couleur": produit.get("couleur", "N/A"),
                "modele": produit.get("modele", "N/A"),
                "confiance": produit.get("confiance", "N/A"),
                "decision": decision.get("statut", "N/A"),
                "nb_candidats": len(data.get("candidats", [])),
                "temps_vision_s": timings.get("temps_vision", "N/A"),
                "temps_ocr_s": timings.get("temps_ocr", "N/A"),
                "id_analyse": data.get("id_analyse", "N/A"),
            }
            # Premier candidat classement
            candidats_cl = classement.get("candidats", [])
            if candidats_cl:
                result["code_tarifaire_1"] = candidats_cl[0].get("code", "N/A")
                result["description_tarifaire_1"] = candidats_cl[0].get("description", "N/A")[:100]

            results.append(result)
            print(f"✅ OK en {elapsed:.1f}s")
            print(f"   Légende : {result['legende'][:150]}")
            print(f"   Objet détecté : {result['objet']}")
            print(f"   Marque : {result['marque']} | Catégorie : {result['categorie']}")
            print(f"   Modèle : {result['modele']} | Confiance : {result['confiance']}")
            print(f"   Décision : {result['decision']} | Candidats : {result['nb_candidats']}")
            if "code_tarifaire_1" in result:
                print(f"   Code tarifaire #1 : {result['code_tarifaire_1']} - {result.get('description_tarifaire_1','')}")
        else:
            results.append({"image": img_name, "statut": f"ERREUR {response.status_code}", "detail": response.text[:300]})
            print(f"❌ Erreur HTTP {response.status_code}: {response.text[:200]}")

    except Exception as e:
        results.append({"image": img_name, "statut": "EXCEPTION", "detail": str(e)})
        print(f"❌ Exception : {e}")

# Résumé final
print(f"\n{'='*60}")
print("📊 RÉSUMÉ DES 10 TESTS")
print(f"{'='*60}")
ok = sum(1 for r in results if r.get("statut") == "OK")
print(f"Résultats OK : {ok}/{len(results)}")
print()
for r in results:
    if r.get("statut") == "OK":
        objet = str(r.get("objet") or "-")
        marque = str(r.get("marque") or "-")
        print(f"  ✅ {r['image']:25s} | {objet:20.20s} | marque={marque:15.15s} | confiance={r.get('confiance')} | {r['temps_total_s']}s")
    else:
        print(f"  ❌ {r['image']:25s} | {r.get('statut')} | {r.get('detail','')[:80]}")

# Sauvegarder les résultats complets
output_file = Path("test_results_10_images.json")
output_file.write_text(json.dumps(results, ensure_ascii=False, indent=2))
print(f"\n💾 Résultats détaillés sauvegardés dans : {output_file.absolute()}")
