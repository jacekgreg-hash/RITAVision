"""Recherche par désignation dans la nomenclature TARIC officielle (§9, §10).

But : au-delà des familles codées dans le moteur tarifaire (chaussures,
téléphonie, horlogerie, meubles), proposer des positions tarifaires pour toute
marchandise en cherchant les mots de l'analyse (nature, caractéristiques,
légende, OCR) dans les désignations officielles FR des 16 725 codes
déclarables de data/tariff/nomenclature_fr.json.

Principes (§29) :
* la recherche est une PREUVE FAIBLE : elle propose des candidats à vérifier,
  jamais un classement confirmé — le statut reste « propose » et la confiance
  plafonne bas ;
* tout vient de la base officielle générée par tools/import_taric.py, rien
  n'est codé en dur ; la normalisation (accents, pluriels) est purement
  linguistique, les synonymes sont explicites et limités.
"""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

NOMENCLATURE_PATH = Path(__file__).resolve().parents[2] / 'data' / 'tariff' / 'nomenclature_fr.json'
NOTES_PATH = Path(__file__).resolve().parents[2] / 'data' / 'tariff' / 'notes_cn_fr.json'

# Mots-outils exclus de la recherche (aucune valeur discriminante).
STOPWORDS = {
    # français
    'avec', 'sans', 'pour', 'dans', 'des', 'les', 'une', 'son', 'sa', 'ses', 'aux', 'au', 'ce', 'cette', 'ces',
    'autre', 'autres', 'plus', 'tres', 'tres', 'faits', 'fait', 'main', 'mains', 'pair', 'paires', 'set',
    'piece', 'pieces', 'partie', 'parties', 'types', 'type', 'sorte', 'sortes', 'meme', 'memes', 'specialement',
    # V3.9.2 : couleurs et descripteurs visuels sans valeur douanière — sources de
    # faux positifs ("blanc" -> chocolat blanc 1704, "gris" -> ardoises, etc.)
    'blanc', 'blanche', 'blanchie', 'noir', 'noire', 'gris', 'grise', 'rouge', 'rouges',
    'vert', 'verte', 'verts', 'bleu', 'bleue', 'jaune', 'orange', 'rose', 'marron',
    'beige', 'dore', 'doree', 'argente', 'argentee', 'clair', 'claire', 'fonce', 'foncee',
    'black', 'white', 'grey', 'gray', 'red', 'green', 'blue', 'yellow', 'pink',
    'brown', 'beige', 'gold', 'silver', 'light', 'dark', 'pale',
    # V3.9.2 : mots de légende qui polluent la recherche par désignation
    'image', 'photo', 'photographie', 'montre', 'logo', 'texte', 'cercle', 'bande',
    'visible', 'partiellement', 'accompagne', 'accompagnee', 'portant', 'inscrit',
    'inscrite', 'ecrit', 'ecrite', 'forme', 'objet', 'mot', 'inscription',
    'specifie', 'specifiees', 'utilisés', 'utilises', 'utilise', 'notamment', 'comporte', 'comportant',
    'peut', 'etre', 'sous', 'leur', 'leurs', 'dont', 'dont', 'et', 'est', 'que', 'qui', 'quo',
    # anglais (la légende/OCR peuvent être en anglais)
    'with', 'without', 'for', 'the', 'and', 'from', 'other', 'others', 'new', 'used', 'made',
    # V3.9.4 : descripteurs visuels de la légende sans valeur douanière —
    # « couleur » faisait classer une tasse en 3207 (couleurs préparées)
    # au lieu de 6912 (vaisselle céramique).
    'couleur', 'couleurs', 'teinte', 'teintes', 'aspect', 'finition', 'apparence',
    'lisse', 'brillant', 'brillante', 'mat', 'mate', 'pale', 'principale', 'principales',
    'interieur', 'interieure', 'exterieur', 'exterieure', 'surface',
    # V3.9.5 (audit marchandises) : mesures, formes et contenants génériques
    # qui matchaient des positions HS4 (taille->2515, poids->6002, matière->9601,
    # modèle->8480, largeur->6002, emballage->3105, contenant->8481, support->5904...)
    'taille', 'poids', 'matiere', 'modele', 'nuance', 'dimension', 'hauteur',
    'largeur', 'longueur', 'epaisseur', 'diametre', 'materiau', 'materiel',
    'presentation', 'emballage', 'contenant', 'support', 'cadre', 'couverture',
    'reliure', 'ronde', 'cylindrique', 'rectangulaire', 'ovale', 'carre', 'carree',
    'plat', 'plate', 'petit', 'petite', 'grand', 'grande',
}

# Synonymes explicites anglais/abréviations -> mot des désignations FR TARIC.
# Liste volontairement courte : chaque entrée est une décision, pas du bruit.
SYNONYMES = {
    'velo': ('bicyclette',), 'bike': ('bicyclette',), 'bicycle': ('bicyclette',),
    'bikes': ('bicyclette',), 'bicycles': ('bicyclette',),
    'drill': ('perceuse',), 'perceuses': ('perceuse',),
    'computer': ('informatique',), 'laptop': ('informatique',), 'ordinateur': ('informatique',),
    'handbag': ('sacs',), 'purse': ('sacs',), 'bag': ('sacs',), 'bags': ('sacs',),
    'chair': ('chaise',), 'chaises': ('chaise',), 'table': ('table',), 'tables': ('table',),
    'lamp': ('lampes',), 'lampe': ('lampes',), 'lampes': ('lampes',),
    'toy': ('jouets',), 'jouet': ('jouets',), 'jouets': ('jouets',),
    # V3.9.3 : objets détectés par la vision mais dont le terme TARIC diffère
    'enceinte acoustique': ('haut-parleur', 'haut-parleurs', 'enceinte'), 
    'enceinte': ('haut-parleur', 'haut-parleurs'),
    'speaker': ('haut-parleur', 'haut-parleurs'),
    'lunettes de soleil': ('lunettes correctrices', 'lunettes protectrices', 'oculaires'),
    'lunettes': ('lunettes correctrices', 'lunettes protectrices'),
    'sunglasses': ('lunettes correctrices', 'lunettes protectrices'),
    'casque de protection': ('coiffes de sécurité', 'articles de coiffure de sécurité'),
    'helmet': ('coiffes de sécurité',),
    'valise': ('malles', 'valises'),
    'sac': ('sac', 'malle', 'valise', 'cartable'),
    'sacs': ('sac', 'malle', 'valise', 'cartable'),
    'backpack': ('sac à dos', 'sacs à dos', 'sacs'),
    'suitcase': ('malles', 'valises'),
    'marteau': ('marteaux',),
    'hammer': ('marteaux',),
    'perceuse': ('perceuses', 'forets'),
    'clavier': ('claviers',),
    'keyboard': ('claviers',),
    'imprimante': ('imprimantes',),
    'printer': ('imprimantes',),
    'raquette': ('raquettes',),
    'racket': ('raquettes',),
    'ballon': ('ballons',),
    'ball': ('ballons',),
    # V3.9.4 : la CN ne connaît pas « tasse » mais « vaisselle » (6912) ; et
    # « cuillère » (féminin) ne matche pas « Cuillers » (masculin) -> synonyme.
    'tasse': ('vaisselle',),
    'mug': ('vaisselle',),
    'bol': ('vaisselle',),
    'assiette': ('vaisselle',),
    'cuillère': ('cuiller',),
    'cuillere': ('cuiller',),
    # V3.9.5 (audit marchandises) : noms courants -> vocabulaire CN des positions
    'casserole': ('menage',),
    'vase': ('decoration',),
    'souris': ('traitement', 'information'),
    'ampoule': ('lampe',),
    'shampoing': ('capillaires',),
    'jean': ('pantalon',),
    'chargeur': ('transformateur',),
    'montre': ('montre-bracelet', 'horlogerie'),
    'brosse': ('brosse',),
}

# Vocabulaire courant -> mots des NOTES EXPLICATIVES de la CN. Chaque entrée
# est ancrée dans un texte officiel, ex. : les bouilloires relèvent de
# « chaudières électriques qui produisent uniquement de l'eau chaude »
# (NENC, sous-positions 8516 10 11 et 8516 10 80).
SYNONYMES_NOTES = {
    'bouilloire': ('chaudiere',),
}

# Matières : elles sont utiles pour chercher dans les désignations mais NON
# pour départager des notes explicatives (les tubes « pour chaudières » en
# acier 7304 ne doivent pas devancer les chauffe-eau 8516 pour une bouilloire).
MATIERES = {
    'acier', 'inox', 'inoxydable', 'metal', 'metaux', 'plastique', 'bois', 'cuir', 'textile',
    'caoutchouc', 'verre', 'aluminium', 'cuivre', 'fonte', 'ceramique', 'porcelaine', 'carton',
    'papier', 'or', 'argent', 'bronze', 'laiton', 'zinc', 'titane', 'nylon', 'polyester', 'coton',
    'laine', 'soie', 'velours', 'daim', 'suede',
}

# Longueur minimale d'un mot indexé/recherché (évite le bruit OCR).
LONGUEUR_MIN = 3
# Confiance maximale d'un candidat issu de la recherche (preuve faible, §29).
CONFIANCE_MAX = 0.60
# Bonus quand le mot apparaît dans la position tarifaire (fragment HS4, le
# « nom » du produit) : distingue le produit lui-même de ses mentions
# accessoires (ex. « casques » position 8518 vs viande « en casque », ou
# bicyclette position 8712 vs pneus « pour bicyclettes » 4011).
# V3.9.3 : augmenté à 2.5 — quand l'objet est détecté (ex: "enceinte"),
# le match dans la position HS4 doit largement dominer les matchs accessoires.
BONUS_POSITION = 3.0


def _normalise(mot: str) -> str:
    """Minuscules sans accents ; pluriel français simplifié (chaussures->chaussure)."""
    m = unicodedata.normalize('NFD', mot.strip().lower())
    m = ''.join(c for c in m if unicodedata.category(c) != 'Mn')
    m = re.sub(r'[^a-z0-9-]', '', m)
    if len(m) > LONGUEUR_MIN and (m.endswith('s') or m.endswith('x')):
        m = m[:-1]
    return m


def _vocabulaire(texte: str) -> list[str]:
    """Mots normalisés et dédupliqués d'un texte, hors mots-outils."""
    mots = []
    vus = set()
    for mot in re.split(r'[^0-9a-zA-ZÀ-ÿ-]+', str(texte or '')):
        n = _normalise(mot)
        if len(n) < LONGUEUR_MIN or n in vus:
            continue
        # Tester aussi la forme plurielle (la normalisation retire le 's'/'x'
        # final : "gris" -> "gri", donc on teste "gri" et "gris" dans STOPWORDS)
        if n in STOPWORDS or (n + 's') in STOPWORDS or (n + 'x') in STOPWORDS:
            continue
        vus.add(n)
        mots.append(n)
    return mots


def _formes(mot: str) -> list[str]:
    """Mot normalisé + ses synonymes normalisés, dédupliqués (pour SYNONYMES).

    V3.9.4 : les valeurs de SYNONYMES sont normalisées ici car l'index est
    construit avec _normalise (« bicyclette » -> index « bicyclette »)."""
    return list(dict.fromkeys((mot,) + tuple(_normalise(s) for s in SYNONYMES.get(mot, ()))))


def _formes_notes(mot: str) -> list[str]:
    """Idem pour SYNONYMES_NOTES (notes explicatives)."""
    return list(dict.fromkeys((mot,) + tuple(_normalise(s) for s in SYNONYMES_NOTES.get(mot, ()))))


@lru_cache(maxsize=1)
def _notes() -> tuple[list[dict], dict[str, list[int]]] | None:
    """Charge les notes explicatives de la CN (absentes = pas de second niveau)."""
    if not NOTES_PATH.exists():
        return None
    with open(NOTES_PATH, encoding='utf-8') as f:
        doc = json.load(f)
    segments = doc['segments']
    index: dict[str, list[int]] = {}
    for i, seg in enumerate(segments):
        vus = set()
        for mot in _vocabulaire(seg['texte']):
            if mot in vus:
                continue
            vus.add(mot)
            index.setdefault(mot, []).append(i)
    return segments, index


def _codes_segment(brut: str) -> tuple[list[str], list[tuple[str, str]]]:
    """« 8516 10 11 et 8516 10 80 » -> codes exacts ; « X à Y » -> plages.

    Les codes de niveau position tarifaire (4 chiffres, ex. « 8516 ») sont
    ignorés : trop larges pour proposer des candidats exploitables.
    """
    exacts: list[str] = []
    plages: list[tuple[str, str]] = []
    trouve = [(m.start(), m.end(), m.group(0).replace(' ', ''))
              for m in re.finditer(r'\b\d{4}(?: \d{2}){0,2}\b', brut)]
    k = 0
    while k < len(trouve):
        _debut, fin, code = trouve[k]
        pont = brut[fin:trouve[k + 1][0]] if k + 1 < len(trouve) else ''
        if 'à' in pont and k + 1 < len(trouve):
            if len(code) >= 6 and len(trouve[k + 1][2]) >= 6:
                plages.append((code.ljust(10, '0'), trouve[k + 1][2].ljust(10, '0')))
            k += 2
            continue
        if len(code) >= 6:
            exacts.append(code.ljust(10, '0'))
        k += 1
    return exacts, plages


def _rechercher_notes(textes: list[str], codes_nomenclature: list[dict],
                     carte: dict[str, dict], limite: int = 5) -> dict:
    """Second niveau de preuve : la nature absente des désignations officielles
    est cherchée dans les notes explicatives de la CN — textes officiels
    d'interprétation qui utilisent le vocabulaire courant.

    La granularité est la PHRASE : une note énumère souvent plusieurs exemples
    (« ... 1. les chauffe-eau...; 2. les chaudières électriques qui produisent
    uniquement de l'eau chaude ») et la phrase qui matche est la justification
    citée au candidat. Le mot de la nature (poids 2) domine ; la légende/OCR
    (poids 0,25, matières exclues) départage (« électrique » distingue la
    bouilloire 8516 des chaudières à vapeur 8402 ou des tubes 7304).
    """
    charge = _notes()
    if charge is None:
        return {'statut': 'aucun_resultat', 'candidats': []}
    segments, index = charge
    nature = _vocabulaire(textes[0]) if textes else []
    formes_nature: list[str] = []
    for mot in nature:
        formes_nature.extend(_formes_notes(mot))
    if not formes_nature:
        return {'statut': 'aucun_resultat', 'candidats': []}
    secondaires = set()
    for t in textes[1:]:
        secondaires.update(_vocabulaire(t))
    secondaires -= MATIERES  # les matières ne départagent pas les notes

    seg_touches = set()
    for forme in formes_nature:
        seg_touches.update(index.get(forme, ()))
    phrases = []  # (score, index segment, phrase)
    for i in seg_touches:
        for phrase in re.split(r'(?<=[.;:!?])\s+', segments[i]['texte']):
            mots_phrase = set(_vocabulaire(phrase))
            if not any(f in mots_phrase for f in formes_nature):
                continue
            hits_sec = secondaires & mots_phrase
            # Proximité nature/secondaire : « chaudières électriques » (le
            # produit, 8516) doit battre « ...pour les centrales électriques »
            # (mention lointaine, 7304).
            tokens = [_normalise(m) for m in re.split(r'[^0-9a-zA-ZÀ-ÿ-]+', phrase)]
            pos_nature = [k for k, tk in enumerate(tokens) if tk in formes_nature]
            pos_sec = [k for k, tk in enumerate(tokens) if tk in secondaires]
            prox = 0.5 if pos_nature and pos_sec and \
                min(abs(a - b) for a in pos_nature for b in pos_sec) <= 2 else 0.0
            # Mention de contexte « pour/de/dans » devant la forme : le produit
            # n'est pas la chose nommée (tubes POUR chaudières, fours DE
            # cimenterie), le classement officiel la cite en passant.
            phrase_norm = ''.join(c for c in unicodedata.normalize('NFD', phrase.lower())
                                  if unicodedata.category(c) != 'Mn')
            contexte = -0.75 if re.search(
                r'\b(?:pour|dans|de)\s+(?:[a-z0-9-]+\s+)?(?:les\s+|la\s+|le\s+)?'
                r'(?:' + '|'.join(re.escape(f) for f in formes_nature) + r')\b',
                phrase_norm) else 0.0
            phrases.append((2.0 + 0.25 * len(hits_sec) + prox + contexte, i, phrase.strip()))
    if not phrases:
        return {'statut': 'aucun_resultat', 'candidats': []}
    phrases.sort(key=lambda p: (-p[0], p[1]))

    candidats = []
    vus_codes = set()
    for score, i, phrase in phrases:
        seg = segments[i]
        exacts, plages = _codes_segment(seg['codes'])
        entrees = []
        for c in exacts:
            if c in carte:
                entrees.append(carte[c])
            else:
                # Code CN8 subdivisé (ex. 8516 10 80) : proposer ses fils TARIC10.
                fils = sorted(k for k in carte if k.startswith(c[:8]) and k not in vus_codes)[:2]
                entrees.extend(carte[k] for k in fils)
        for c, fin in plages:
            entrees.extend(carte[code10] for code10 in sorted(carte)
                           if c <= code10 <= fin and code10 not in vus_codes)
        citation = phrase[:220] + ('…' if len(phrase) > 220 else '')
        for e in entrees[:3]:
            if e['code10'] in vus_codes:
                continue
            vus_codes.add(e['code10'])
            candidats.append({
                'code': e['code'],
                'code10': e['code10'],
                'designation': e['designation'],
                'confiance': round(min(0.45, 0.20 + 0.10 * score), 2),
                'raisons': [f'note explicative officielle de la CN (segment « {seg["codes"]} ») : '
                            f'« {citation} »'],
                'taux_indicatif_droits': f"{e['taux_pays_tiers']:.3f}" if e['taux_pays_tiers'] is not None else None,
                'statut': 'propose',
            })
        if len(candidats) >= limite:
            break
    if not candidats:
        return {'statut': 'aucun_resultat', 'candidats': []}
    return {'statut': 'candidats', 'source': 'notes_explicatives', 'candidats': candidats[:limite]}


@lru_cache(maxsize=1)
def _index() -> tuple[list[dict], dict[str, list[int]], dict[str, set[int]]]:
    """Charge la nomenclature, l'index inversé mot -> indices de codes, et
    l'index des mots de la position tarifaire (fragments HS4)."""
    with open(NOMENCLATURE_PATH, encoding='utf-8') as f:
        doc = json.load(f)
    codes = doc['codes']
    index: dict[str, list[int]] = {}
    index_position: dict[str, set[int]] = {}
    for i, c in enumerate(codes):
        vus = set()
        for mot in _vocabulaire(c['designation']):
            if mot in vus:
                continue
            vus.add(mot)
            index.setdefault(mot, []).append(i)
        for mot in _vocabulaire(c.get('position') or ''):
            index_position.setdefault(mot, set()).add(i)
    return codes, index, index_position


def rechercher(textes: list[str], limite: int = 5) -> dict:
    """Cherche les positions tarifaires dont la désignation correspond aux textes.

    Pondération : les premiers textes (nature, caractéristiques) comptent plus
    que la légende/OCR (preuves faibles). Retourne des candidats au statut
    « propose », jamais une confirmation (§29).
    """
    codes, index, index_position = _index()
    # Garde (§11 : ne pas inventer) : si la nature (premier texte) est connue
    # mais absente de la nomenclature — ex. « bouilloire », mot que la CN
    # n'utilise pas — on tente les NOTES EXPLICATIVES (textes officiels
    # d'interprétation, qui utilisent le vocabulaire courant) avant de refuser.
    if textes:
        nature = _vocabulaire(textes[0])
        if nature:
            trouve = any(any(index.get(forme, ()) for forme in _formes(mot)) for mot in nature)
            if not trouve:
                carte = {c['code10']: c for c in codes}
                resultat_notes = _rechercher_notes(textes, codes, carte, limite)
                if resultat_notes['candidats']:
                    return resultat_notes
                return {'statut': 'aucun_resultat', 'candidats': [],
                        'raison': "nature non trouvée dans la nomenclature officielle ; les autres "
                                  'mots (matière, couleur, marque) ne suffisent pas à proposer une '
                                  'position tarifaire'}
    poids_texte = (8.0, 2.0, 1.0, 1.0, 1.0)  # V3.9.3 : nature détectée très dominante (8.0)
    scores: dict[int, dict] = {}
    # V3.9.3 : pour la nature (rang 0), on collecte d'abord les matchs dans la
    # position HS4 uniquement. Si on en trouve, les matchs accessoires (désignation
    # seule) sont ignorés — sinon "lunettes" classerait en 4202 (étuis à lunettes).
    position_only: dict[int, dict] = {}
    # V3.9.5 : NOM-TÊTE — si le premier mot de la nature (l'objet nommé) a un
    # match de POSITION dans la nomenclature (signal fort : l'objet est nommé
    # en tête de position HS4), le rang 0 ne porte QUE sur lui. Si le nom-tête
    # n'a que des matchs de désignation (ex. « perceuse » n'est pas en tête de
    # la position 8467 « Outils à main... »), on garde tous les mots du rang 0.
    nature_mots = _vocabulaire(textes[0]) if textes else []
    head_ok = False
    head_pos = False
    if nature_mots:
        head_formes = _formes(nature_mots[0])
        # Restriction au nom-tête UNIQUEMENT s'il a un match de POSITION
        # (signal fort). Sinon (ex. « perceuse » absent des têtes de position),
        # on garde tous les mots du rang 0 (« électrique » départage 8467).
        head_pos = any(index_position.get(f) for f in head_formes)
        head_ok = head_pos
        # V3.9.7 : si le nom-tête matche des positions dans PLUSIEURS chapitres
        # (bouteille : 7010 verre ET 3923 plastique), la matière doit départager.
        head_pos_chapitres = {codes[i]['code10'][:2] for f in head_formes for i in index_position.get(f, ())}
        head_pos_multi = len(head_pos_chapitres) > 1
    rang0_desig: dict[int, dict] = {}  # matchs de désignation du rang 0 (en attente)
    for rang, texte in enumerate(textes):
        poids = poids_texte[min(rang, len(poids_texte) - 1)]
        mots = _vocabulaire(texte)
        if rang == 0 and head_ok:
            mots = [nature_mots[0]]
        for mot in mots:
            # Le mot et ses synonymes dédoublonnés (ex. « vélo » -> bicyclette).
            # V3.9.4 : une matière (acier, céramique...) pèse moins qu'un nom
            # d'objet — « cuillère en acier inoxydable » doit viser 8215,
            # pas 7218 (lingots d'aciers inoxydables).
            # V3.9.7 : MAIS si le nom-tête n'a aucun match de position, la
            # matière/usage devient le discriminant (bouteille plastique 3923
            # vs verre 7010 se joue sur la matière).
            if mot in MATIERES:
                poids_mot = poids * (0.35 if (head_pos and not head_pos_multi) else 1.2)
            else:
                poids_mot = poids
            formes = _formes(mot)
            for forme in formes:
                for i in index.get(forme, ()):  # O(1) par forme
                    if rang == 0 and i in index_position.get(forme, set()):
                        # V3.9.6 : si le nom-tête a un synonyme avec match de
                        # position, le synonyme prime sur le mot brut (« tasse »
                        # -> « vaisselle » 6912, pas une position accessoire 8422
                        # contenant « tasse »).
                        if (forme == mot and mot in SYNONYMES
                                and any(index_position.get(_normalise(s)) for s in SYNONYMES[mot])):
                            continue
                        # V3.9.3 : le mot doit être dans les 3 premiers mots de la
                        # position HS4 (le nom principal du produit), pas dans une
                        # mention accessoire type "étuis à lunettes" (4202).
                        pos_mots = _vocabulaire(codes[i].get('position') or '')
                        # Un article de maroquinerie (« sac ») ne matche PAS une
                        # position d'emballage générique (« Boîtes, sacs, pochettes
                        # en papier » = 4819) : le nom principal y est « boîtes ».
                        if (forme in ('sac', 'sacs', 'malles', 'valises', 'cartables')
                                and pos_mots and (pos_mots[0] in ('boite', 'coffret', 'pochette', 'cornet', 'enveloppe', 'sachet') or 'emballage' in pos_mots[:6])):
                            continue
                        # V3.9.6 : un synonyme doit être en tête de position (2
                        # premiers mots) — « vaisselle » ne doit pas matcher
                        # « machines à laver la vaisselle » (8422).
                        limite = 2 if forme != mot else 6
                        if forme in pos_mots[:limite]:
                            s = position_only.setdefault(i, {'score': 0.0, 'raisons': set()})
                            s['score'] += poids_mot * (1 + BONUS_POSITION)
                            s['raisons'].add(f'position tarifaire contenant « {mot} »')
                        continue
                    if rang == 0:
                        # Rang 0 hors position : on met de côté — si un match de
                        # position du nom-tête existe, il prime (ex. « lunettes »
                        # ne doit pas classer en 4202 « étuis à lunettes »).
                        s = rang0_desig.setdefault(i, {'score': 0.0, 'raisons': set()})
                        s['score'] += poids_mot
                        s['raisons'].add(f'désignation contenant « {mot} »')
                        continue
                    s = scores.setdefault(i, {'score': 0.0, 'raisons': set()})
                    s['score'] += poids_mot
                    # V3.9.6 : le bonus de position ne s'applique qu'au rang 0
                    # (la nature) — un mot accessoire (« mandrin », « bouchon »)
                    # ne doit pas cumuler le bonus position.
                    if rang == 0 and i in index_position.get(forme, set()):
                        s['score'] += poids_mot * BONUS_POSITION
                        s['raisons'].add(f'position tarifaire contenant « {mot} »')
                    else:
                        s['raisons'].add(f'désignation contenant « {mot} »')
    # Fusion : matchs position (poids x(1+BONUS)) + matchs de désignation du
    # rang 0 — le score de position domine largement (32 vs 8), pas besoin de
    # jeter les matchs de désignation (« perceuse » en désignation de 8467).
    for i, s in position_only.items():
        t = scores.setdefault(i, {'score': 0.0, 'raisons': set()})
        t['score'] += s['score']
        t['raisons'].update(s['raisons'])
    for i, s in rang0_desig.items():
        t = scores.setdefault(i, {'score': 0.0, 'raisons': set()})
        t['score'] += s['score']
        t['raisons'].update(s['raisons'])
    # V3.9.6 : rerank sémantique local (embeddings des positions HS4) sur les
    # meilleurs candidats lexicaux — hybride pour les ambiguïtés que les
    # mots-clés seuls ne tranchent pas. Optionnel : jamais bloquant.
    try:
        from server.tariff.semantic import rerank_semantique
        scores = rerank_semantique(textes, codes, scores)
    except Exception:
        pass
    if not scores:
        return {'statut': 'aucun_resultat', 'candidats': []}

    # Les codes CN8 (terminés par 00) sont des points d'entrée plus pertinents
    # que leurs subdivisions TARIC10 — léger bonus pour garder le code le plus
    # général en tête.
    def bonus(c: dict) -> float:
        return 0.5 if c['code10'].endswith('00') else 0.0

    tries = sorted(scores.items(),
                   key=lambda kv: (-(kv[1]['score'] + bonus(codes[kv[0]])), codes[kv[0]]['code10']))
    # V3.9.5 : GATE CHAPITRE — si le nom-tête matche en position dans UN SEUL
    # chapitre HS, on ne garde que ce chapitre. Tue la classe d'erreurs
    # « la matière gagne » : cuillère -> 8215 (ch. 82), pas 7218 (ch. 72).
    # Si plusieurs chapitres matchent en position (bouteille : 7010 verre ET
    # 3923 plastique), PAS de gate : la matière doit départager.
    if tries and head_ok:
        chapitres_pos = {codes[i]['code10'][:2] for i in position_only}
        if len(chapitres_pos) == 1:
            chapitre = next(iter(chapitres_pos))
            tries = [kv for kv in tries if codes[kv[0]]['code10'][:2] == chapitre]
    meilleur = tries[0][1]['score'] + bonus(codes[tries[0][0]])
    candidats = []
    for i, s in tries[:limite]:
        c = codes[i]
        relative = (s['score'] + bonus(c)) / meilleur if meilleur else 0.0
        candidats.append({
            'code': c['code'],
            'code10': c['code10'],
            'designation': c['designation'],
            'confiance': round(min(CONFIANCE_MAX, 0.15 + 0.45 * relative), 2),
            'raisons': sorted(s['raisons'])[:4],
            'taux_indicatif_droits': f"{c['taux_pays_tiers']:.3f}" if c['taux_pays_tiers'] is not None else None,
            'statut': 'propose',
        })
    return {'statut': 'candidats', 'source': 'designation', 'candidats': candidats}
