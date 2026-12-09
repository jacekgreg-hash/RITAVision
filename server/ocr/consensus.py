"""Consensus OCR et seconde passe sur image agrandie (#5 et #3 du tableau).

#5 — ENSEMBLE : quand deux moteurs OCR lisent la même image, une ligne lue par
les deux est bien plus fiable qu'une ligne lue par un seul (erreurs OCR
indépendantes). `consensus_ocr` vote ligne par ligne : garde les lectures
corroborées, marque les isolées, conserve les scores.

#3 — ZONES : le texte petit (logo, étiquette, languette) est souvent raté sur
l'image entière. Une seconde passe sur l'image agrandie ×2 (recadrée sur la
zone centrale) récupère une partie de ces lectures ; `fusionner_lectures`
mutualise les deux passes sans doublon.

Les deux fonctions sont pures (testables sans service OCR) ; l'appel effectif
est piloté par RITA_OCR_CONSENSUS / RITA_OCR_UPSCALE dans ocr/select.py.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path


def _norm_ligne(texte: str) -> str:
    """Normalisation de comparaison : minuscules, sans accents, séparateurs
    unifiés (« P-6000 » = « P. 6000 » = « P 6000 »), espaces compactés."""
    t = unicodedata.normalize('NFD', str(texte or '').lower())
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    t = re.sub(r'[-._/]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def consensus_ocr(resultats: list[dict], min_lecteurs: int = 2) -> dict:
    """Vote ligne par ligne entre plusieurs lectures OCR.

    `resultats` : sorties de `ocr_detailed` (moteurs différents).
    Retourne un dict au même contrat + meta.consensus :
    - text : lignes corroborées par >= min_lecteurs moteurs, puis lignes isolées ;
    - meta.consensus : {corroborees, isolees, moteurs}.
    """
    moteurs = [r.get('meta', {}).get('ocr_engine_used') or r.get('service') or f'moteur{i}'
               for i, r in enumerate(resultats)]
    vues: dict[str, dict] = {}  # clé normalisée -> {'texte': str, 'lecteurs': set(), 'score': float|None}
    for moteur, res in zip(moteurs, resultats):
        for texte in res.get('text') or []:
            cle = _norm_ligne(texte)
            if not cle:
                continue
            entree = vues.setdefault(cle, {'texte': str(texte).strip(), 'lecteurs': set(), 'score': None})
            entree['lecteurs'].add(moteur)
            if entree['score'] is None:
                entree['score'] = None
    corroborees = [e for e in vues.values() if len(e['lecteurs']) >= min_lecteurs]
    isolees = [e for e in vues.values() if len(e['lecteurs']) < min_lecteurs]
    # ordre stable : ordre d'apparition dans le premier moteur qui les a vues
    premier = [r for res in resultats for r in (res.get('text') or [])]
    rang = {_norm_ligne(t): i for i, t in enumerate(premier) if _norm_ligne(t)}
    corroborees.sort(key=lambda e: rang.get(_norm_ligne(e['texte']), 10**6))
    isolees.sort(key=lambda e: rang.get(_norm_ligne(e['texte']), 10**6))
    textes = [e['texte'] for e in corroborees] + [e['texte'] for e in isolees]
    base = dict(resultats[0]) if resultats else {}
    base.update({
        'text': textes,
        'scores': base.get('scores') or [],
        'meta': {
            **(base.get('meta') or {}),
            'consensus': {
                'corroborees': len(corroborees),
                'isolees': len(isolees),
                'moteurs': moteurs,
            },
        },
    })
    return base


def fusionner_lectures(lignes_a: list[str], lignes_b: list[str]) -> list[str]:
    """Union ordonnée de deux passes OCR, sans doublons (comparaison normalisée).

    La lecture de la passe principale (a) garde sa forme ; une ligne de la
    seconde passe (b) n'est ajoutée que si aucune ligne de a ne lui correspond.
    """
    vues = {_norm_ligne(t) for t in lignes_a if _norm_ligne(t)}
    out = [str(t).strip() for t in lignes_a if str(t).strip()]
    for t in lignes_b or []:
        cle = _norm_ligne(t)
        if cle and cle not in vues:
            vues.add(cle)
            out.append(str(t).strip())
    return out


def preparer_image_agrandie(path: Path, facteur: float = 2.0, taille_max: int = 2000) -> Path | None:
    """Crée une copie agrandie ×`facteur` de l'image (texte petit plus lisible).

    Retourne le chemin du fichier temporaire, ou None si l'image est déjà
    grande (l'agrandissement n'apporte rien et coûte du temps).
    """
    try:
        from PIL import Image
        with Image.open(path) as im:
            im = im.convert('RGB')
            if max(im.size) >= taille_max:
                return None
            nouvelle = (int(im.width * facteur), int(im.height * facteur))
            agrandie = im.resize(nouvelle, Image.Resampling.LANCZOS)
        import tempfile
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.jpg')
        agrandie.save(tmp.name, format='JPEG', quality=92)
        return Path(tmp.name)
    except Exception:
        return None
