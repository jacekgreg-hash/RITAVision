"""Ajoute une VRAIE fiche produit au catalogue local (data/catalog/products.json).

Usage :
  python tools/add_catalog_product.py --id mon-produit --brand "Nike" \
      --object "chaussure de sport" --model "P-6000" \
      [--reference ...] [--chars "noir,lacets"] [--image data/reference_images/PHOTO.jpg]

L'image (photo propre / libre de droits, déposée dans data/reference_images/)
active la similarité visuelle locale (jusqu'à +0.55 doublon exact).

Nettoyage des fiches de démo (biais « doublon exact » avec le corpus de test) :
  python tools/add_catalog_product.py --prune-test-fixtures
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'data' / 'catalog' / 'products.json'
REF_DIR = ROOT / 'data' / 'reference_images'


def prune_test_fixtures() -> None:
    data = json.loads(CATALOG.read_text(encoding='utf-8'))
    gardes = [p for p in data['products'] if p.get('source') != 'corpus_test']
    supprimees = [p for p in data['products'] if p.get('source') == 'corpus_test']
    data['products'] = gardes
    data['catalog_version'] = '0.5-propre'
    CATALOG.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    # images de référence devenues orphelines (on garde les fixtures d'origine)
    for p in supprimees:
        img = p.get('image')
        if img:
            f = REF_DIR / img
            if f.exists():
                f.unlink()
    print(f'{len(supprimees)} fiches de démo retirées, {len(gardes)} restantes (fixtures d’origine conservées)')


def add_product(args) -> None:
    data = json.loads(CATALOG.read_text(encoding='utf-8'))
    products = data.setdefault('products', [])
    if any(p.get('id') == args.id for p in products):
        raise SystemExit(f'id déjà présent : {args.id}')
    image_name = None
    if args.image:
        src = Path(args.image)
        if not src.exists():
            raise SystemExit(f'image introuvable : {src}')
        REF_DIR.mkdir(parents=True, exist_ok=True)
        image_name = src.name.upper()
        shutil.copyfile(src, REF_DIR / image_name)
    products.append({
        'id': args.id,
        'brand': args.brand,
        'object': args.object,
        'model': args.model,
        'reference': args.reference,
        'characteristics': [c.strip() for c in (args.chars or '').split(',') if c.strip()],
        'visual_profile': [c.strip() for c in (args.chars or '').split(',') if c.strip()],
        'image': image_name,
        'source': 'fiche_produit',
    })
    CATALOG.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'fiche ajoutée : {args.id} ({args.brand} / {args.object} / {args.model})' +
          (f' + image {image_name}' if image_name else ''))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--prune-test-fixtures', action='store_true')
    ap.add_argument('--id'); ap.add_argument('--brand'); ap.add_argument('--object')
    ap.add_argument('--model'); ap.add_argument('--reference')
    ap.add_argument('--chars', default='')
    ap.add_argument('--image')
    args = ap.parse_args()
    if args.prune_test_fixtures:
        prune_test_fixtures()
    else:
        if not (args.id and args.brand and args.object):
            raise SystemExit('--id, --brand et --object requis')
        add_product(args)


if __name__ == '__main__':
    main()
