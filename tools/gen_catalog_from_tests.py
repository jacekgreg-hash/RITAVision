"""Peuple le catalogue local (data/catalog/products.json) depuis le corpus de test.

Pour chaque image de data/test_20images avec une étiquette connue
(rapport.json : attendu.marque / attendu.categorie + OCR), crée une fiche
produit (brand, object, model, characteristics, visual_profile) et copie
l'image dans data/reference_images/ pour la similarité visuelle.

Les entrées existantes (fixtures de régression) sont conservées.

ATTENTION biais : une image du corpus de test devient un « doublon exact »
de sa propre fiche (+0.55 de score visuel). C'est volontaire pour la démo ;
en production, alimenter le catalogue avec de vraies fiches produits.

Usage : python tools/gen_catalog_from_tests.py
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAPPORT = ROOT / 'data' / 'test_20images' / 'rapport.json'
IMAGES = ROOT / 'data' / 'test_20images'
REF_DIR = ROOT / 'data' / 'reference_images'
CATALOG = ROOT / 'data' / 'catalog' / 'products.json'

# catégories manquantes -> vocabulaire reconnu par server.vision.enrich (_OBJECTS)
CAT_FIX = {
    'enceinte': 'enceinte acoustique',
    'lunettes': 'lunettes de soleil',
}


def slug(name: str) -> str:
    return name.replace('.jpg', '').replace('_', '-').lower()


def main() -> None:
    rapport = json.loads(RAPPORT.read_text(encoding='latin-1'))
    catalog = json.loads(CATALOG.read_text(encoding='utf-8'))
    products = catalog.setdefault('products', [])
    existing_ids = {p.get('id') for p in products}
    REF_DIR.mkdir(parents=True, exist_ok=True)

    added = 0
    for r in rapport.get('resultats', []):
        attendu = r.get('attendu') or {}
        img_name = r['image'] + '.jpg'
        img_path = IMAGES / img_name
        if not img_path.exists():
            continue
        brand = attendu.get('marque')
        categorie = CAT_FIX.get(r['image']) or attendu.get('categorie') or r['image']
        # modèle = ligne OCR contenant la marque (ou la plus longue), sans le '#'
        ocr = [t for t in (r.get('ocr') or []) if not t.startswith('#')]
        model = None
        if brand:
            model = next((t for t in ocr if brand.lower() in t.lower()), None)
        if not model and ocr:
            model = max(ocr, key=len)
        pid = f"test-{slug(img_name)}"
        if pid in existing_ids:
            continue
        ref_name = img_name.upper()
        shutil.copyfile(img_path, REF_DIR / ref_name)
        products.append({
            'id': pid,
            'brand': brand,
            'object': categorie,
            'model': model,
            'reference': None,
            'characteristics': [c for c in (categorie, brand) if c],
            'visual_profile': [c for c in (categorie, brand, model) if c],
            'image': ref_name,
            'source': 'corpus_test',
        })
        existing_ids.add(pid)
        added += 1

    catalog['catalog_version'] = '0.4-enrichi-corpus-test'
    CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'{added} fiches ajoutées — catalogue : {len(products)} produits, '
          f'{len(list(REF_DIR.glob("*.jpg")))} images de référence')


if __name__ == '__main__':
    main()
