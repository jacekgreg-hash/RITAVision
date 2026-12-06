"""Test de l'API RITA Vision sur les 10 images B (hors des 10 premières)."""
import json
import time
from pathlib import Path

import requests

BASE_URL = "http://127.0.0.1:8000/api/v1/analysis"
IMAGES_DIR = Path("data/test_pieges")

images = [
    "casque_antibruit.jpg", "casque_musique.jpg", "ballon_baudruche.jpg", "ballon_montgolfiere.jpg",
    "montre_meca.jpg", "montre_smart.jpg", "raquette_tennis.jpg",
    "raquette_pingpong.jpg", "enceinte_bt.jpg", "smartphone.jpg",
]

results = []
for img_name in images:
    img_path = IMAGES_DIR / img_name
    print(f"\n=== {img_name} ===", flush=True)
    start = time.time()
    try:
        with img_path.open("rb") as f:
            response = requests.post(BASE_URL, files={"image": (img_name, f, "image/jpeg")}, timeout=300)
        elapsed = time.time() - start
        if response.status_code == 200:
            d = response.json()
            p = d.get("produit", {})
            cl = (d.get("classement", {}).get("candidats") or [])
            ext = d.get("recherche_externe") or {}
            r = {
                "image": img_name,
                "statut": "OK",
                "temps_s": round(elapsed, 2),
                "marque": p.get("marque"),
                "objet": p.get("objet"),
                "modele_candidate": p.get("modele_candidate"),
                "modele_statut": p.get("modele_statut"),
                "decision": d.get("decision_candidat", {}).get("statut"),
                "confiance": d.get("decision_candidat", {}).get("confiance"),
                "marge": d.get("decision_candidat", {}).get("marge_sur_second"),
                "nb_candidats": len(d.get("candidats", [])),
                "ext": ext.get("statut"),
                "legende": (d.get("perception", {}).get("legende") or "")[:200],
                "code_1": cl[0].get("code") if cl else None,
                "desc_1": (cl[0].get("description") or "")[:80] if cl else None,
            }
            results.append(r)
            print(f"  OK {elapsed:.1f}s | marque={r['marque']} | obj={r['objet']} | modele={r['modele_candidate']}({r['modele_statut']}) | {r['decision']} {r['confiance']} | code={r['code_1']} | ext={r['ext']}")
        else:
            results.append({"image": img_name, "statut": f"ERREUR {response.status_code}", "detail": response.text[:200]})
            print(f"  ERREUR {response.status_code}")
    except Exception as e:
        results.append({"image": img_name, "statut": "EXCEPTION", "detail": str(e)})
        print(f"  EXCEPTION {e}")

ok = sum(1 for r in results if r.get("statut") == "OK")
print(f"\nRESUME: {ok}/10 OK")
Path("test_results_10_pieges.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("sauvegardé dans test_results_10_pieges.json")
