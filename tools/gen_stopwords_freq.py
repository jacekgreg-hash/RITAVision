"""Génère data/stopwords_freq_fr.json : mots français les plus fréquents.

Source : FrequencyWords (hermitdave/FrequencyWords, content/2018/fr/fr_50k.txt,
mots + fréquence par milliard de mots), téléchargée ou déposée localement dans
data/brands_import/. On garde les mots au-delà d'un seuil de fréquence
(env STOPWORD_FREQ_MIN, défaut 100 par milliard) — ce sont des mots grammaticaux
et courants (« cercle », « dirigeable », « mobile »…) qu'aucun registre de marques
ne reflète fidèlement.

Usage : python tools/gen_stopwords_freq.py [chemin/fr_50k.txt]
"""
from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMPORT_DIR = ROOT / 'data' / 'brands_import'
OUT = ROOT / 'data' / 'stopwords_freq_fr.json'
SOURCE_URL = 'https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/fr/fr_50k.txt'


def main() -> None:
    import sys
    seuil = float(os.getenv('STOPWORD_FREQ_MIN', '5000'))  # par milliard
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if path is None:
        local = sorted(IMPORT_DIR.glob('fr_*.txt'))
        if local:
            path = local[0]
        else:
            print(f'téléchargement de {SOURCE_URL} …')
            IMPORT_DIR.mkdir(parents=True, exist_ok=True)
            path = IMPORT_DIR / 'fr_50k.txt'
            urllib.request.urlretrieve(SOURCE_URL, path)
    mots = []
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        parts = line.split()
        if len(parts) == 2:
            mot, freq = parts[0], float(parts[1])
            if freq >= seuil:
                mots.append(mot)
    OUT.write_text(json.dumps({
        'source': 'FrequencyWords content/2018/fr (fr_50k.txt), seuil >= %g/milliard' % seuil,
        'count': len(mots),
        'stopwords': sorted(set(mots)),
    }, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{len(mots)} mots fréquents (>= {seuil}/milliard) écrits dans {OUT}')


if __name__ == '__main__':
    main()
