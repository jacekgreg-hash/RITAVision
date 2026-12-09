"""Détection déterministe de marque, avec limites de mot.

Correctif V2.13.7 : l'ancienne version cherchait la marque par simple
sous-chaîne (« vans » dans « advanced », « lego » dans « elegant »).
Ici la marque doit être un mot entier (ou une suite de mots entiers).

La liste est un point de départ : elle est complétée à l'exécution par les
marques du catalogue local (voir `known_brands`).
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

SEED_BRANDS: tuple[str, ...] = (
    'Nike', 'Adidas', 'Puma', 'New Balance', 'ASICS', 'Reebok', 'Converse',
    'Vans', 'Under Armour', 'Apple', 'Samsung', 'Sony', 'Bosch', 'Makita',
    'DeWalt', 'Canon', 'Nikon', 'Lego', 'Dyson', 'Philips', 'Xiaomi',
    # V2.14.1 : horlogerie
    'Seiko', 'Casio', 'Citizen', 'Swatch', 'Tissot', 'Timex', 'Fossil',
    'Festina', 'Rolex',
    # V2.14.1 : téléphonie / électronique
    'Nokia', 'Motorola', 'OnePlus', 'Oppo', 'Alcatel', 'Wiko', 'HTC',
    'Fairphone', 'LG', 'Panasonic', 'Toshiba',
    # V2.14.1 : électroménager / cuisine
    'Siemens', 'Miele', 'Electrolux', 'Whirlpool', 'Indesit', 'Brandt',
    'Moulinex', 'Tefal', 'SEB', 'Rowenta', 'KitchenAid', 'Kenwood',
    'Nespresso', 'Krups', 'Russell Hobbs',
    # V2.14.1 : outillage
    'Hilti', 'Facom', 'Stanley', 'Milwaukee', 'Ryobi', 'Einhell', 'Metabo',
    'Black & Decker',
    # V2.14.1 : audio
    'JBL', 'Bose', 'Sennheiser', 'Beats', 'Marshall',
    # V2.14.1 : informatique
    'Lenovo', 'Asus', 'Acer', 'Dell', 'Logitech', 'Epson', 'TP-Link',
    # V2.14.1 : sport / mode
    'Salomon', 'Decathlon', 'Quechua', 'Wilson', 'Babolat', 'Mizuno',
    'Fila', 'Kappa', 'Umbro', 'Skechers', 'Lacoste', 'Ralph Lauren',
    "Levi's", 'Zara', 'Uniqlo', 'Timberland', 'Dr. Martens', 'Crocs',
    'Birkenstock', 'Columbia', 'Patagonia', 'Clarks',
    # V2.14.1 : meuble / déco / jouets
    'IKEA', 'Conforama', 'Maisons du Monde', 'Playmobil', 'Fisher-Price',
    'Hot Wheels', 'Ravensburger', 'Hasbro',
)


@lru_cache(maxsize=1)
def _catalog_brands() -> tuple[str, ...]:
    try:
        # Import tardif : évite toute dépendance circulaire au chargement.
        from server.candidates.engine import load_catalog
        return tuple(sorted({str(p.get('brand')).strip() for p in load_catalog() if p.get('brand')}))
    except Exception:
        return ()


_DEPOSITED_FILE = Path(__file__).resolve().parents[2] / 'data' / 'brands_deposited.json'


@lru_cache(maxsize=1)
def _deposited_brands() -> tuple[str, ...]:
    """Libellés de marques déposées importés localement (tools/import_brands.py).

    Fichier local uniquement — aucun appel API à chaque analyse. Libellés
    seuls, sans données personnelles (RGPD)."""
    try:
        data = json.loads(_DEPOSITED_FILE.read_text(encoding='utf-8'))
        brands = data.get('brands') if isinstance(data, dict) else data
        return tuple(str(b).strip() for b in (brands or []) if b and str(b).strip())
    except Exception:
        return ()


def known_brands(extra: tuple[str, ...] | list[str] = ()) -> list[str]:
    seen: dict[str, str] = {}
    for b in (*SEED_BRANDS, *_catalog_brands(), *_deposited_brands(), *extra):
        b = str(b or '').strip()
        if b:
            seen.setdefault(b.lower(), b)
    return sorted(seen.values(), key=len, reverse=True)


@lru_cache(maxsize=1)
def _stopwords() -> frozenset[str]:
    """Mots français fréquents (data/stopwords_fr.json) — garde-fou slogans."""
    try:
        data = json.loads((Path(__file__).resolve().parents[2] / 'data' / 'stopwords_fr.json').read_text(encoding='utf-8'))
        return frozenset(w.lower() for w in data.get('stopwords', []))
    except Exception:
        return frozenset()


def _build_index(brands) -> tuple[dict[str, str], dict[tuple[str, str], list[tuple[str, tuple[str, ...]]]]]:
    words: dict[str, str] = {}
    bigrams: dict[tuple[str, str], list[tuple[str, tuple[str, ...]]]] = {}
    stop = _stopwords()
    seed_lower = {b.lower() for b in SEED_BRANDS} | {b.lower() for b in _catalog_brands()}
    for brand in brands:
        toks = tuple(re.findall(r"[0-9A-Za-zÀ-ÿ'&.-]+", brand.lower()))
        if not toks:
            continue
        if len(toks) == 1:
            if (len(toks[0]) < 4 or toks[0] in stop) and toks[0] not in seed_lower:
                continue
            words.setdefault(toks[0], brand)
        else:
            # slogan/générique : tous les tokens sont des mots fréquents, ou
            # >= 50 % d'entre eux (ex. « CERCLE ROUGE », « NI AUTRE »)
            n_stop = sum(1 for t in toks if t in stop)
            if (n_stop == len(toks) or (len(toks) >= 2 and n_stop / len(toks) >= 0.5)) and brand.lower() not in seed_lower:
                continue
            bigrams.setdefault((toks[0], toks[1]), []).append((brand, toks))
    return words, bigrams


@lru_cache(maxsize=1)
def _seed_index() -> tuple[dict[str, str], dict[tuple[str, str], list[tuple[str, tuple[str, ...]]]]]:
    """Index restreint aux marques sûres (seed + catalogue) — prioritaire."""
    return _build_index((*SEED_BRANDS, *_catalog_brands()))


@lru_cache(maxsize=1)
def _brand_index() -> tuple[dict[str, str], dict[tuple[str, str], list[tuple[str, tuple[str, ...]]]]]:
    """Index complet (seed + catalogue + marques déposées importées).

    Évite de lancer une regex par marque (lent avec 50 000 entrées) : la
    recherche devient O(mots du texte). Les garde-fous faux positifs sont
    dans _build_index."""
    return _build_index(known_brands())


def find_brand(text: str | None, extra: tuple[str, ...] | list[str] = ()) -> str | None:
    """Retourne la marque connue présente comme mot entier dans `text`, sinon None.

    Recherche indexée (tokens/bigrammes) : O(mots du texte), même avec des
    dizaines de milliers de marques déposées. Repli sur l'ancienne boucle
    regex si `extra` est fourni (cas rare des tests)."""
    text = str(text or '')
    if not text.strip():
        return None
    if extra:
        for brand in known_brands(extra):
            pattern = r'(?<![0-9A-Za-zÀ-ÿ])' + re.escape(brand).replace(r'\ ', r'\s+') + r'(?![0-9A-Za-zÀ-ÿ])'
            if re.search(pattern, text, flags=re.IGNORECASE):
                return brand
        return None
    low = text.lower()
    toks = re.findall(r"[0-9A-Za-zÀ-ÿ'&.-]+", low)
    if not toks:
        return None
    seed_words, seed_bigrams = _seed_index()
    words, bigrams = _brand_index()

    def _cherche(words, bigrams):
        # Marques composées d'abord : le bigramme (toks[i], toks[i+1]) ouvre des
        # candidats, mais on ne retient que si TOUTE la séquence de tokens de la
        # marque est présente consécutivement (sinon « sur un » suffirait à
        # valider le slogan « SUR UN PLATEAU »).
        best: str | None = None
        for i in range(len(toks) - 1):
            for brand, btoks in bigrams.get((toks[i], toks[i + 1]), ()):
                if tuple(toks[i:i + len(btoks)]) == btoks:
                    if best is None or len(brand) > len(best):
                        best = brand
        if best:
            return best
        # Mots simples : on prend le hit le plus long (« longchamp » > « ovale »).
        best = None
        for t in toks:
            hit = words.get(t)
            if hit and (best is None or len(hit) > len(best)):
                best = hit
        return best

    # 1) Priorité aux marques sûres (seed + catalogue) : Seiko, HP, JBL…
    hit = _cherche(seed_words, seed_bigrams)
    if hit:
        return hit
    # 2) Sinon, marques déposées (INPI/EUIPO importées localement).
    return _cherche(words, bigrams)


def _lev(a: str, b: str, cap: int = 2) -> int:
    """Distance de Levenshtein, arrêtée à `cap` (suffisant pour du fuzzy OCR)."""
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        best = i
        for j, cb in enumerate(b, 1):
            v = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
            cur.append(v)
            best = min(best, v)
        if best > cap:
            return cap + 1
        prev = cur
    return prev[-1]


def find_brand_fuzzy(text: str | None) -> str | None:
    """Marque par fuzzy matching (OCR bruité) — distance de Levenshtein.

    S'applique UNIQUEMENT aux marques sûres (seed + catalogue, ~100 entrées,
    pas aux 50k INPI) : un token OCR de len>=5 à distance <=1 (ou <=2 si
    len>=9) d'une marque connue. Ex. « LISSE » -> non, mais « NIIKE » -> Nike.
    """
    text = str(text or '')
    toks = re.findall(r"[0-9A-Za-zÀ-ÿ'&.-]+", text.lower())
    if not toks:
        return None
    candidates = [b for b in (*SEED_BRANDS, *_catalog_brands()) if b]
    best: str | None = None
    best_d = 99
    for t in toks:
        if len(t) < 5:
            continue
        for brand in candidates:
            bl = brand.lower()
            d = _lev(t, bl, cap=2)
            if d <= (1 if len(t) < 9 else 2) and d < best_d:
                # on évite les faux positifs type "sale" -> "Seiko" (d=2)
                if d == 2 and len(t) < 9:
                    continue
                best, best_d = brand, d
    return best
