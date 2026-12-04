"""Import des libellés de marques déposées (TMview/EUIPO ou DATA INPI) en local.

Principe : on ne stocke QUE le libellé de la marque (texte), jamais le
titulaire ni aucune donnée personnelle (RGPD — voir RGPD.md). Le résultat
est un fichier local data/brands_deposited.json, lu une fois au démarrage
par server.utils.brands.known_brands(). Aucun appel API à chaque analyse.

Sources acceptées (export téléchargé au préalable sur data/brands_import/) :
  - TMview (EUIPO) : agrège EUTM + registres nationaux UE (dont INPI) — défaut
  - DATA INPI : marques déposées en France depuis 1976
Formats lus : .json (liste d'objets avec champ mark/mark_text/text/label,
ou liste de chaînes) ou .csv (colonne mark/mark_text/text/label/marque).

Garde-fous : cap 50 000 (défaut), longueur 3-40, stoplist, dédoublonnage
insensible à la casse, tri par nombre de classes Nice si disponible.

Usage :
  python tools/import_brands.py [chemin_export ...]   (défaut : data/brands_import/, formats json/csv/xml)
  python tools/import_brands.py --fetch               (API officielle EUIPO, EUTM — nécessite
                                                      EUIPO_CLIENT_ID / EUIPO_CLIENT_SECRET)
  NICE_CLASSES=9,18,25 python tools/import_brands.py  (filtre par classes de Nice)
"""
from __future__ import annotations

import csv
import html
import json
import os
import re
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMPORT_DIR = ROOT / 'data' / 'brands_import'
OUT = ROOT / 'data' / 'brands_deposited.json'

MAX_BRANDS = 50_000
MIN_LEN, MAX_LEN = 3, 40
STOPLIST = {
    'marque', 'shop', 'store', 'collection', 'boutique', 'online', 'official',
    'group', 'holding', 'company', 'international', 'paris', 'france', 'europe',
    # mots grammaticaux français (articles, pronoms, prépositions, verbes usuels)
    'le', 'la', 'les', 'un', 'une', 'des', 'du', 'de', 'et', 'ou', 'ni', 'car',
    'ce', 'cet', 'cette', 'ces', 'son', 'sa', 'ses', 'mon', 'ma', 'mes', 'ton', 'ta', 'tes',
    'leur', 'leurs', 'notre', 'nos', 'votre', 'vos', 'est', 'sont', 'etre', 'être', 'avoir',
    'ai', 'as', 'a', 'avons', 'avez', 'ont', 'pour', 'par', 'dans', 'sur', 'sous', 'avec',
    'sans', 'chez', 'vers', 'entre', 'ici', 'rien', 'tout', 'tous', 'toute', 'toutes', 'plus',
    'moins', 'très', 'bien', 'peu', 'comme', 'quand', 'que', 'qui', 'quoi', 'dont', 'où', 'y',
    'en', 'au', 'aux', 'je', 'tu', 'il', 'elle', 'nous', 'vous', 'ils', 'elles', 'me', 'te',
    'se', 'moi', 'toi', 'lui', 'eux', 'fait', 'faire', 'avoir', 'etre', 'aller',
    # Mots grammaticaux très fréquents déposés comme marques
    'ici', 'rien', 'tout', 'tous', 'une', 'des', 'les', 'mes', 'ses', 'nos',
    'vos', 'leur', 'leurs', 'cet', 'cette', 'ces', 'son', 'sa', 'leur',
    # Noms d'objets du domaine douane — déposés comme marques mais ce sont d'abord
    # des noms communs dans nos légendes
    'velo', 'vélo', 'vtt', 'sac', 'table', 'ballon', 'montre', 'casque',
    'chaussure', 'enceinte', 'clavier', 'lunettes', 'marteau', 'perceuse',
    'telephone', 'téléphone', 'smartphone', 'ordinateur', 'imprimante',
    'fauteuil', 'valise', 'raquette', 'jouet', 'velocipede', 'siege', 'siège',
    'lit', 'chaise', 'lampe', 'armoire', 'commode', 'etagere', 'étagère',
    'canape', 'canapé', 'velo', 'moto', 'auto', 'voiture', 'velo',
}
_TEXT_FIELDS = ('mark', 'Mark', 'mark_text', 'text', 'label', 'marque', 'brand', 'word_mark')
_CLASS_FIELDS = ('nice_classes', 'classes', 'ClassNumber', 'class_number')


def _libelles(path: Path):
    """Yield (libellé, nb_classes) depuis un export json ou csv.

    JSON : parsing EN STREAMING (JSONDecoder.raw_decode par morceaux) pour
    supporter les exports INPI de plusieurs Go sans charger le fichier en RAM.
    """
    if path.suffix.lower() == '.zip':
        # Archive (ex. export EUTM data.europa.eu) : on lit le 1er fichier
        # utile (.csv/.xml/.json) trouvé dedans, en streaming via le zip.
        import zipfile
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.lower().endswith(('.csv', '.xml', '.json')) and not n.endswith('/')]
            if not names:
                return
            inner = z.open(names[0])
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=Path(names[0]).suffix, delete=False) as tmp:
                shutil.copyfileobj(inner, tmp)
                tmp_path = Path(tmp.name)
        try:
            yield from _libelles(tmp_path)
        finally:
            tmp_path.unlink(missing_ok=True)
        return
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8', errors='replace', newline='') as f:
            for row in csv.DictReader(f):
                for k in _TEXT_FIELDS:
                    if row.get(k):
                        yield row[k], 0, set()
                        break
        return
    if path.suffix.lower() == '.xml':
        # Bulk XML (ex. export EUTM) : on extrait en streaming le contenu des
        # balises de libellé connues, sans parser tout le fichier en mémoire.
        tag_re = re.compile(r'<(?:markText|mark|wordMark|text|label|trademarkName|brandName)[^>]*>(.*?)</(?:markText|mark|wordMark|text|label|trademarkName|brandName)>', re.I | re.S)
        class_re = re.compile(r'<(?:niceClass|classNumber|class)[^>]*>\s*(\d+)\s*<', re.I)
        buf = ''
        with path.open(encoding='utf-8', errors='replace') as f:
            while True:
                chunk = f.read(8 * 1024 * 1024)
                if not chunk:
                    break
                buf += chunk
                for m in tag_re.finditer(buf):
                    yield m.group(1), 0, set()
                # compacte en gardant une marge pour une balise coupée
                if len(buf) > 16 * 1024 * 1024:
                    buf = buf[-1024:]
        for m in tag_re.finditer(buf):
            yield m.group(1), 0, set()
        return
    decoder = json.JSONDecoder()
    buf = ''
    pos = 0          # index de lecture dans buf — jamais de re-slice par objet (O(n))
    started = False
    CHUNK = 8 * 1024 * 1024

    def _emit(obj):
        if isinstance(obj, str):
            yield obj, 0, set()
        elif isinstance(obj, dict):
            txt = next((obj.get(k) for k in _TEXT_FIELDS if obj.get(k)), None)
            if txt:
                classes = next((obj.get(k) for k in _CLASS_FIELDS if obj.get(k)), 0)
                clist = {str(c).strip() for c in classes} if isinstance(classes, list) else set()
                n = len(clist) if clist else int(classes or 0)
                yield str(txt), n, clist

    with path.open(encoding='utf-8', errors='replace') as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            buf += chunk
            if not started:
                # saute l'ouverture du tableau racine (mais pas le 1er '{')
                while pos < len(buf) and buf[pos] in ' \t\r\n[':
                    pos += 1
                started = True
            while True:
                # saute séparateurs entre objets
                while pos < len(buf) and buf[pos] in ' \t\r\n,':
                    pos += 1
                if pos >= len(buf) or buf[pos] not in '{[':
                    break
                try:
                    obj, end = decoder.raw_decode(buf, pos)
                except json.JSONDecodeError:
                    break  # objet incomplet : attendre le prochain morceau
                pos = end
                yield from _emit(obj)
            # compacte le buffer une seule fois par morceau (garde la fin intacte)
            if pos > CHUNK:
                buf = buf[pos:]
                pos = 0


_STOPWORDS_FILE = ROOT / 'data' / 'stopwords_fr.json'


_STOP_CACHE: set[str] | None = None


def _stopwords() -> set[str]:
    global _STOP_CACHE
    if _STOP_CACHE is None:
        try:
            data = json.loads(_STOPWORDS_FILE.read_text(encoding='utf-8'))
            _STOP_CACHE = {w.lower() for w in data.get('stopwords', [])}
        except Exception:
            _STOP_CACHE = set()
    return _STOP_CACHE


# Stoplist manuelle de base (vit dans le code, préservée à chaque régénération) :
# mots grammaticaux, couleurs, matières, noms d'objets du domaine douane, sports.
EXTRA_STOPWORDS = (
    'tennis', 'ping-pong', 'ping pong', 'football', 'basket', 'basketball', 'rugby',
    'golf', 'ski', 'natation', 'jogging', 'fitness', 'yoga', 'boxe', 'volley',
    'dirigeable', 'dirigeables', 'aérostat', 'aerostat', 'sportif', 'sportifs', 'sportive',
    'cercle', 'rond', 'ovale', 'carré', 'carre', 'rectangle', 'triangle', 'logo', 'dessin',
    # couleurs / matières / descripteurs visuels fréquents (lestés à l'origine dans
    # la stoplist manuelle du fichier, restaurés ici dans le code)
    'jaune', 'clair', 'claire', 'couleur', 'couleurs', 'teinte', 'nuance', 'ton', 'tons',
    'orange', 'hashtag', 'hashtags', 'bleu', 'vert', 'rouge', 'noir', 'blanc', 'gris', 'marron',
    'rose', 'violet', 'beige', 'brun', 'doré', 'argenté', 'transparent', 'multicolore', 'uni', 'unis',
    'produit', 'produits', 'trottinette', 'trottinettes', 'scooter', 'article', 'articles', 'goods',
    'icône', 'icone', 'icônes', 'machine', 'machines', 'head', 'heads', 'brother', 'brothers',
    'acier', 'inox', 'plastique', 'coton', 'cuir', 'laine', 'soie', 'verre', 'bois',
    'métal', 'metal', 'bambou', 'osier', 'rotin', 'velours', 'tissu',
    'photo', 'image', 'dessin', 'logo', 'illustration', 'objet', 'forme', 'taille',
)


def _write_stopwords(dynamiques: set[str], total_libelles: int) -> None:
    """Écrit data/stopwords_fr.json = stoplist de base (code) + stopwords détectés
    automatiquement (fréquence dans le registre). brands.py lit ce fichier :
    une seule source de vérité pour l'import ET le runtime."""
    base = {w.lower() for w in STOPLIST} | {w.lower() for w in EXTRA_STOPWORDS}
    # + liste de fréquences linguistiques FR (data/stopwords_freq_fr.json, générée
    # par tools/gen_stopwords_freq.py) : mots très fréquents de la langue.
    try:
        freq = json.loads((ROOT / 'data' / 'stopwords_freq_fr.json').read_text(encoding='utf-8')).get('stopwords', [])
        base |= {w.lower() for w in freq}
    except Exception:
        pass
    fusion = sorted(base | {w.lower() for w in dynamiques})
    _STOPWORDS_FILE.write_text(json.dumps({
        'note': 'Stoplist de base (tools/import_brands.py) + détection auto (tokens présents dans >= 0.05% des libellés déposés = mot commun). Régénéré par tools/import_brands.py.',
        'date_import': date.today().isoformat(),
        'nb_base': len(base),
        'nb_detectees_auto': len(dynamiques),
        'stopwords': fusion,
    }, ensure_ascii=False, indent=1), encoding='utf-8')
    global _STOP_CACHE
    _STOP_CACHE = set(fusion)


def _valide(libelle: str) -> bool:
    v = libelle.strip()
    if not (MIN_LEN <= len(v) <= MAX_LEN):
        return False
    if v.lower() in STOPLIST:
        return False
    if re.fullmatch(r'[0-9\W]+', v):          # purement numérique/symboles
        return False
    if not re.search(r'[A-Za-zÀ-ÿ]', v):      # aucune lettre
        return False
    # Garde-fous stopwords (détection auto : fréquence dans le registre) :
    # un libellé composé UNIQUEMENT de mots fréquents est un slogan/générique
    # (« SUR UN PLATEAU ») ; un libellé multi-mots dont >= 50 % des tokens sont
    # des mots fréquents aussi (« CERCLE ROUGE », « NI AUTRE »).
    toks = re.findall(r"[0-9A-Za-zÀ-ÿ'&.-]+", v.lower())
    if not toks:
        return False
    stop = _stopwords()
    n_stop = sum(1 for t in toks if t in stop or t in STOPLIST)
    if n_stop == len(toks):
        return False
    if len(toks) >= 2 and n_stop / len(toks) >= 0.5:
        return False
    return True


def fetch_euipo(limit: int = MAX_BRANDS) -> list[tuple[str, int, set]]:
    """Interroge l'API officielle EUIPO (Trademark search) et yield les libellés EUTM.

    Prérequis : inscription sur https://dev.euipo.europa.eu (produit
    « Trademark search » ; vérification d'identité requise), puis :
        EUIPO_CLIENT_ID / EUIPO_CLIENT_SECRET en variables d'env.
    Endpoints surchargeables : EUIPO_API_BASE, EUIPO_TOKEN_URL.
    Le token OAuth2 expire toutes les 2 h : on le renouvelle à chaque session.
    """
    import requests
    cid = os.getenv('EUIPO_CLIENT_ID', '')
    csec = os.getenv('EUIPO_CLIENT_SECRET', '')
    if not cid or not csec:
        raise SystemExit('EUIPO_CLIENT_ID / EUIPO_CLIENT_SECRET manquants — inscription requise sur dev.euipo.europa.eu')
    token_url = os.getenv('EUIPO_TOKEN_URL', 'https://api-portal.euipo.europa.eu/auth/realms/ipo/protocol/openid-connect/token')
    base = os.getenv('EUIPO_API_BASE', 'https://api-portal.euipo.europa.eu/trademark-search/v1')
    tok = requests.post(token_url, data={'grant_type': 'client_credentials'},
                        auth=(cid, csec), timeout=30).json()
    headers = {'Authorization': f"Bearer {tok['access_token']}", 'Accept': 'application/json'}
    out = []
    page, size = 0, 100
    while len(out) < limit:
        r = requests.get(f'{base}/trademarks', headers=headers,
                         params={'page': page, 'size': size, 'q': 'markText=goo=*'}, timeout=60)
        r.raise_for_status()
        data = r.json()
        items = data.get('results') or data.get('items') or data.get('trademarks') or []
        if not items:
            break
        for it in items:
            txt = it.get('markText') or it.get('mark') or it.get('wordMark') or ''
            classes = it.get('niceClasses') or it.get('classNumbers') or []
            clist = {str(c).strip() for c in classes} if isinstance(classes, list) else set()
            if txt:
                out.append((str(txt), len(clist), clist))
        page += 1
    return out


def main() -> None:
    import sys
    # Filtre optionnel par classes de Nice (ex. NICE_CLASSES=9,18,25,28) :
    # ne garde que les marques déposées dans au moins une de ces classes.
    nice_filter = {c.strip() for c in os.getenv('NICE_CLASSES', '').split(',') if c.strip()}
    argv = sys.argv[1:]
    if '--fetch' in argv:
        argv.remove('--fetch')
        paths = []
        extra = fetch_euipo()
    else:
        extra = []
        paths = [Path(a) for a in argv] or sorted(IMPORT_DIR.glob('*.json')) + sorted(IMPORT_DIR.glob('*.csv')) + sorted(IMPORT_DIR.glob('*.xml')) + sorted(IMPORT_DIR.glob('*.zip'))
    if not paths and not extra:
        print(f'Aucun export trouvé dans {IMPORT_DIR} — y déposer un fichier TMview/INPI d\'abord, ou utiliser --fetch.')
        return
    from collections import Counter
    marques: dict[str, list] = {}  # key -> [count, max_classes, Counter(formes)]
    token_freq: Counter = Counter()  # fréquence de chaque token dans tous les libellés
    total = 0

    def _all():
        for p in paths:
            yield from _libelles(p)
        yield from extra

    for p in paths:
        print(f'  lecture de {p.name} ({p.stat().st_size // (1024*1024)} Mo)…')
    if extra:
        print(f'  API EUIPO : {len(extra)} libellés reçus')
    for libelle, nclasses, classes in _all():
        total += 1
        libelle = html.unescape(libelle).strip()
        # compte les tokens de TOUT libellé (même non retenu) pour mesurer
        # la fréquence réelle des mots dans le registre
        for t in re.findall(r"[0-9A-Za-zÀ-ÿ'&.-]+", libelle.lower()):
            token_freq[t] += 1
        if nice_filter and not (classes & nice_filter):
            continue
        if _valide(libelle):
            key = libelle.lower()
            entry = marques.get(key)
            if entry is None:
                marques[key] = [1, nclasses, Counter([libelle])]
            else:
                entry[0] += 1
                entry[1] = max(entry[1], nclasses)
                entry[2][libelle] += 1
    # Détection automatique des mots communs : un token présent dans >= 0,2 %
    # des libellés déposés (min. 50 occurrences) est un mot générique, pas un
    # nom de marque (« sur », « un », « mobile », « cercle »…). Cela évite
    # d'allonger la stoplist manuelle à chaque faux positif.
    pct = float(os.getenv('STOPWORD_FREQ_PCT', '0.05'))  # % des libellés, ajustable
    seuil = max(20, int(pct / 100.0 * max(1, total)))
    stopwords_auto = {t for t, c in token_freq.items() if c >= seuil}
    print(f'  stopwords auto-détectés (>= {seuil} occurrences sur {total} libellés) : {len(stopwords_auto)}')
    _write_stopwords(stopwords_auto, total)
    # Tri par fréquence (nb de dépôts) — une marque déposée 500 fois est une
    # vraie marque connue — puis par nb de classes, cap à MAX_BRANDS.
    top = sorted(marques.items(), key=lambda kv: (-kv[1][0], -kv[1][1], kv[0]))[:MAX_BRANDS]
    # On garde la forme (casse) la plus fréquente pour chaque libellé.
    brands = [forms.most_common(1)[0][0] for _, (_, _, forms) in top]
    src = 'DATA INPI (marques françaises, bulk)'
    if extra:
        src += ' + API EUIPO (EUTM)'
    if paths:
        src += ' + exports locaux data/brands_import/'
    out = {
        'source': src + ' — libellés de marques déposées uniquement',
        'date_import': date.today().isoformat(),
        'count': len(top),
        'note': 'Libellés seuls — aucun titulaire ni donnée personnelle (RGPD).',
        'brands': brands,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{len(top)} libellés écrits dans {OUT}')


if __name__ == '__main__':
    main()
