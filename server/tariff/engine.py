"""Moteur de classification tarifaire (§9, §10, §11, §31.3 du cahier des charges).

Principes :
* le moteur est SÉPARÉ de l'IA (§9) : il reçoit les faits identifiés (nature,
  matière, fonction...) et applique des règles déterministes sur une base
  tarifaire elle aussi séparée du code (§10, data/tariff/tariff_base.json) ;
* il peut retourner PLUSIEURS candidats quand une information manque (§9) ;
* il indique quelles informations permettraient de départager les candidats
  (§11) — le moteur d'orchestration en fait des questions ciblées (§31.3) ;
* jamais de code « confirmé » : le résultat est une PROPOSITION, la décision
  finale reste à l'utilisateur (§29) ;
* les taux affichés sont INDICATIFS et dépendent de l'origine (préférences UE,
  accords) — ils ne constituent pas un calcul fiscal (§16, moteur séparé).

L'« IA propose, les données officielles vérifient, le moteur tarifaire décide
et l'utilisateur conserve le contrôle. » (§29)
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from server.tariff.search import rechercher
from server.tariff.profondeur import plafonner
from server.tariff.rti import conforter
from server.tariff.lexique import DESCRIPTEURS

_BASE_PATH = Path(__file__).resolve().parents[2] / 'data' / 'tariff' / 'tariff_base.json'

# Attribution des valeurs de discriminant : mots observés dans les preuves
# (caractéristiques enrichies, légende, OCR) -> valeur de la base tarifaire.
_DISCRIMINATORS = {
    'tige': (
        ('cuir', (r'\bcuirs?\b', r'\bleathers?\b')),
        ('textile', (r'\bmesh(es)?\b', r'\btoiles?\b', r'\btissus?\b', r'\btextiles?\b', r'\bcanvas\b', r'\bmaill\w*\b')),
        ('plastique/caoutchouc', (r'\bplastiques?\b', r'\bplastic\b', r'\bcaoutchouc\b', r'\brubbers?\b')),
    ),
    'type_appareil': (
        ('smartphone', (r'\btactile\b', r'\btouchscreens?\b', r'\btouch screen\b', r'\bsmartphones?\b')),
        ('classique', (r'\bclaviers?\b', r'\bkeyboards?\b', r'\bTouches\b', r'\bfeature phones?\b')),
    ),
    'mouvement': (
        ('automatique', (r'\bautomatic\b', r'\bautomatiques?\b', r'\bremontage automatique\b', r'\bmécaniques?\b')),
        ('numerique', (r'\bnumériques?\b', r'\bnumeriques?\b', r'\bdigital\b', r'\bLCD\b')),
        ('quartz', (r'\bquartz\b', r'\bpile\b', r'\bélectriques?\b')),
    ),
    'matiere_principale': (
        ('bois', (r'\bbois\b', r'\bwood\b', r'\bchênes?\b', r'\bhêtres?\b', r'\bpins?\b', r'\bmahogany\b', r'\bverni\b')),
        ('plastique', (r'\bplastiques?\b', r'\bplastic\b', r'\bPVC\b')),
        ('métal', (r'\bmétals?\b', r'\bmétaux\b', r'\bmetal\b', r'\bmétalliques?\b', r'\baciers?\b', r'\baluminium\b')),
    ),
}


@lru_cache(maxsize=1)
def load_base() -> dict:
    """Charge la base tarifaire (§10 : données séparées du code)."""
    with open(_BASE_PATH, encoding='utf-8') as f:
        return json.load(f)


def _family_for(nature: str) -> tuple[str, dict] | tuple[None, None]:
    nature = str(nature or '').strip().lower()
    base = load_base()
    for key, fam in base['familles'].items():
        if nature in [str(n).lower() for n in fam['natures']]:
            return key, fam
    return None, None


# Mots vides à retirer d'une légende pour en extraire les mots-clés utiles.
_MOTS_VIDES_LEGENDE = {
    'cet', 'cette', 'ces', 'image', 'photo', 'photographie', 'figure', 'montre',
    'avec', 'sans', 'sur', 'dans', 'sous', 'une', 'un', 'des', 'les', 'le', 'la',
    'de', 'du', 'et', 'en', 'au', 'aux', 'est', 'sont', 'que', 'qui', 'this', 'the',
    'shows', 'showing', 'picture', 'visible', 'partiellement', 'partiellement',
    'accompagné', 'accompagnée', 'accompagnant', 'portant', 'inscrit', 'inscrite',
    'écrit', 'écrite', 'permettant', 'identifier', 'précisément', 'marchandise',
    'aucun', 'autre', 'élément', 'détail', 'caractéristique', 'distinctive',
    # Couleurs et matières communes : sources de faux positifs dans la nomenclature
    # (ex: "blanc" -> chocolat blanc 1704, "gris" -> ...)
    'blanc', 'blanche', 'noir', 'noire', 'gris', 'grise', 'rouge', 'vert', 'verte',
    'bleu', 'bleue', 'jaune', 'orange', 'rose', 'marron', 'beige', 'doré', 'dore',
    'argenté', 'argent', 'black', 'white', 'grey', 'gray', 'red', 'green', 'blue',
    'yellow', 'orange', 'pink', 'brown', 'beige', 'gold', 'silver', 'cercle',
    'bande', 'verticale', 'logo', 'texte', 'mot', 'inscription', 'forme', 'objet',
    # V3.9.2 : mots de légende qui matchent des positions TARIC sans rapport
    'nature', 'physique', 'chimiques', 'chimique', 'précisément', 'permettant',
    'identifier', 'marchandise', 'élément', 'aucun', 'sa', 'son',
    # V3.9.8 : descripteurs de légende — SOURCE UNIQUE dans lexique.py
} | set(DESCRIPTEURS)


def _mots_cles_legende(caption: str) -> str:
    """Extrait les mots-clés utiles d'une légende pour la recherche par désignation.

    « Cette image montre un logo avec le texte WEDO » -> « logo texte WEDO »
    """
    mots = []
    for mot in re.split(r'[^0-9a-zA-ZÀ-ÿ\-]+', str(caption or '')):
        m = mot.strip().lower()
        if len(m) >= 3 and m not in _MOTS_VIDES_LEGENDE:
            mots.append(mot.strip())
    return ' '.join(mots[:8]) if mots else str(caption or '')


# Éléments SECONDAIRES nommés juste avant une matière : celle-ci ne définit pas
# la pièce qui départage (mesuré au banc §26 : « semelle extérieure en
# caoutchouc » faisait classer la TIGE en caoutchouc ; « renforts en cuir » en
# cuir — renforts d'une tige mesh). Fenêtre courte (45 caractères) : « tige en
# cuir avec lacets » reste valable, « marque Nike ... matières textiles » aussi.
_ELEMENTS_SECONDAIRES = re.compile(
    r'\b(renforts?|accents?|empiècements?|détails?|doublure|languette|bandes?|'
    r'semelles?|sole|insoles?|coutures?|œillets?)\b[^|]{0,45}$',
    re.IGNORECASE)


def _detect_discriminator(family_key: str, texts: list[str]) -> str | None:
    """Valeur du critère de départage, déterministe, à partir des preuves texte.

    Chaque occurrence est validée contre son contexte : une matière attachée à
    un élément secondaire (semelle, renforts...) ne départage pas la position.
    """
    haystack = ' | '.join(str(t or '') for t in texts if t)
    for value, patterns in _DISCRIMINATORS.get(family_key, ()):
        for p in patterns:
            for match in re.finditer(p, haystack, flags=re.IGNORECASE):
                avant = haystack[max(0, match.start() - 45):match.start()]
                if _ELEMENTS_SECONDAIRES.search(avant):
                    continue  # matière d'un élément secondaire : sans valeur de départage
                return value
    return None


# V3.9.3 : mapping direct objet détecté -> codes TARIC prioritaires.
# Quand la vision a identifié la nature (ex: "lunettes de soleil"), on connaît
# le chapitre concerné — inutile de chercher dans toute la nomenclature.
# Chaque entrée : (codes CN8 prioritaires, désignation courte).
_OBJETS_VERS_CODES = {
    # 9003 = montures et parties, 9004 = lunettes elles-memes : une paire de
    # solaires releve de 9004 (V3.10.12 — "Ray-Ban Aviator" sortait en 9003).
    'lunettes de soleil': ['9004'],
    'casque de protection': ['6506', '6707'],
    'casque audio': ['8518'],
    'enceinte acoustique': ['851822', '851830'],
    'sac': ['4202'],
    'valise': ['4202'],
    'marteau': ['8205'],
    'perceuse': ['8467'],
    'tournevis': ['8205'],
    # V3.10.13 — trois mappings visaient le mauvais chapitre, révélé par l'audit
    # de cohérence (le champ ne citait jamais l'objet) :
    # clés de serrage = 8204 ; scies = 8202 ; brosses à dents = 9603 (9608 = stylos).
    'clé': ['8204'],
    'clé usb': ['8523'],
    'scie': ['8202'],
    'outil': ['8205', '8206', '8207'],
    'vélo': ['8712'],
    'trottinette': ['8711'],
    'raquette': ['9506'],
    'enceinte acoustique': ['851822', '851830'],
    'ballon': ['9506'],
    'jouet': ['9503', '9504', '9505'],
    'clavier': ['8471', '9405'],
    'imprimante': ['8443'],
    'ordinateur': ['8471'],
    'tablette': ['8471'],
    'casque audio': ['8518'],
    # V3.9.4 : vaisselle et couverts (constaté en test mobile : une tasse en
    # céramique partait en 3207, une cuillère inox en 7218)
    'tasse': ['6912'],
    'mug': ['6912'],
    'cuillère': ['8215'],
    # V3.9.5 : audit marchandises courantes (mapping chapitre quand la vision
    # a posé la nature)
    'casserole': ['7323'],
    'vase': ['7013'],
    'souris': ['8471'],
    'ampoule': ['8539'],
    'shampoing': ['3305'],
    'jean': ['6203'],
    'brosse à dents': ['9603'],
    'chargeur': ['8504'],
    'télécommande': ['8526'],
    # NB : pas de mapping 'montre' ici — la famille horlogerie gère le
    # discriminant « mouvement » (9101 vs 9102), le mapping casserait ce test.
    'serviette': ['6302'],
    'oreiller': ['9404'],
    'parapluie': ['6601'],
    'portefeuille': ['4202'],
    'ceinture': ['4203', '9021'],
    'manteau': ['6101', '6102', '6110'],
    't-shirt': ['6109'],
    'lampe': ['9405'],
    'couteau': ['8211', '8208'],
    # Sieges : 9401 et non 9403 « autres meubles » (V3.10.12 — un fauteuil
    # IKEA sortait en "autres meubles en metal").
    'fauteuil': ['9401'], 'chaise': ['9401'], 'canape': ['9401'], 'siège': ['9401'],
}


# Natures trop vagues pour désigner un chapitre : l'étiquette lue par OCR peut
# les préciser (« # PERCEUSE », « # ENCEINTE ») — c'est une preuve, pas une
# supposition (banc 20 photos : un outil sortait en 8207, outils de forage).
_NATURES_GENERIQUES = {'outil', 'objet', 'appareil', 'marchandise', 'produit', 'article', 'bien'}


def _nature_depuis_ocr(ocr_text: list | None, nature: str) -> str:
    """Précise une nature vide ou générique avec un objet nommé sur l'étiquette."""
    if nature and nature not in _NATURES_GENERIQUES:
        return nature
    texte = ' '.join(str(t) for t in (ocr_text or [])).lower()
    if not texte.strip():
        return nature
    for cle in _OBJETS_VERS_CODES:
        if re.search(rf'\b{re.escape(cle)}\b', texte):
            return cle
        if re.search(rf'\b{re.escape(cle.split()[0])}\b', texte):
            return cle
    return nature


# Écart de confiance en dessous duquel deux candidats sont une hésitation à
# soumettre à l'utilisateur, et non un choix tranché par les preuves.
ECART_HESITATION = 0.15


def _assurer_question_de_departage(result: dict) -> None:
    """§31.3 : plusieurs positions possibles = une question obligatoire.

    Le moteur pouvait rendre quatre candidats avec `questions` vide : il hésitait
    sans le dire, et l'utilisateur devait deviner le critère dans les
    désignations officielles. Inversement, un candidat unique gardait le statut
    « candidats_a_departager » alors qu'il n'y avait rien à départager.
    """
    candidats = result.get('candidats') or []
    if not candidats or result.get('questions'):
        return
    if len(candidats) == 1:
        result['statut'] = 'candidat_dominant'
        result['informations_manquantes'] = []
        return
    # Une vraie hésitation : le second candidat est au niveau du premier. Un
    # candidat nettement devant (0,60 contre 0,26) est un choix, pas un doute.
    ecart = float(candidats[0].get('confiance') or 0) - float(candidats[1].get('confiance') or 0)
    if ecart > ECART_HESITATION:
        result['statut'] = 'candidat_dominant'
        result['informations_manquantes'] = []
        return
    codes = ', '.join(c['code'] for c in candidats[:5])
    # Les avis de classement ne tranchent pas seuls (V3.10.14 : sur « clavier »,
    # un avis couvre 8471 30 00 « machine avec clavier et écran » et désignerait
    # le mauvais code). Ils sont cités : l'utilisateur voit la preuve et décide.
    avis = []
    for c in candidats[:5]:
        rtc = c.get('rtc') or {}
        if rtc.get('nb'):
            ref = (rtc.get('exemples') or [{}])[0].get('ref')
            avis.append(f"{c['code']} : {rtc['nb']} avis similaire(s), ex. {ref}")
        else:
            avis.append(f"{c['code']} : aucun avis similaire")
    result['questions'] = [{
        'champ': 'criteres_complementaires',
        'question': f"Plusieurs positions restent possibles ({codes}) : quel critère de "
                    "leurs désignations officielles permet de les départager ? "
                    "Avis de classement (indicatif, à vérifier dans la décision) — "
                    + ' ; '.join(avis),
        'impact': 'choix entre ' + codes,
    }]
    result['informations_manquantes'] = ['critère de départage entre ' + codes]


def propose_classement(produit: dict, caption: str = '', ocr_text: list | None = None) -> dict:
    """Propose des positions tarifaires candidates (jamais une certitude).

    Entrée : le dict `produit` de la réponse d'analyse (objet, marque,
    caracteristiques...) + les preuves texte (légende, OCR)."""
    base = load_base()
    nature = str((produit or {}).get('objet') or '').strip().lower()
    nature = _nature_depuis_ocr(ocr_text, nature)
    family_key, family = _family_for(nature)
    # Désambiguïsation contextuelle (légende + OCR), calculée AVANT la famille :
    # elle prime sur le mapping par famille quand elle s'applique.
    contexte = (str(caption or '') + ' ' + ' '.join(str(t) for t in (ocr_text or []))).lower()
    codes_prio = None
    question_concurrence = None
    # Règles contextuelles prioritaires (s'appliquent même sans mapping direct,
    # pour ne pas court-circuiter les familles qui posent des questions §9/§29) :
    # « montre » connectée -> 8517 62 OU 9102 12 ; « ballon » aérostat -> 8801.
    if nature == 'montre' and any(w in contexte for w in ('connectée', 'connectee', 'smart', 'apple watch', 'numérique', 'numerique')):
        # V3.10.13 : une montre connectée n'est pas « une montre » par défaut.
        # Les avis de classement tranchent sur la fonction de communication :
        # 8517 62 00 si la montre émet et reçoit des appels sans téléphone,
        # 9102 12 00 sinon (« ne permettant pas de rappeler le dernier numéro »).
        # Le mapping précédent choisissait 9102 sans jamais regarder ce critère.
        codes_prio = ['851762', '910212']
        question_concurrence = {
            'champ': 'fonction_communication',
            'question': "La montre permet-elle d'émettre et de recevoir des appels sans "
                        "téléphone associé (module de communication autonome) ?",
            'impact': '8517 62 00 si oui ; 9102 12 00 si la communication est absente ou '
                      'accessoire (avis de classement sur des montres intelligentes)',
        }
    elif nature == 'ballon' and any(w in contexte for w in ('aérostat', 'aerostat', 'montgolfière', 'montgolfiere', 'dirigeable', 'ballon dirigeable')):
        codes_prio = ['8801']
    elif nature == 'téléphone' and any(w in contexte for w in ('smartphone', 'mobile', 'iphone', 'android', 'gsm', '4g', '5g', 'cellulaire')):
        codes_prio = ['851713']
    elif nature in _OBJETS_VERS_CODES:
        codes_prio = list(_OBJETS_VERS_CODES[nature])
        # « raquette » : tennis de table/ping-pong -> 9506 11 ; raquette de
        # tennis -> 9506 51 (9506 61, c'est la BALLE de tennis — confusion
        # corrigée en V3.10.12 : « raquette Wilson » remontait « Balles de tennis »).
        if nature == 'raquette':
            if any(w in contexte for w in ('ping-pong', 'ping pong', 'tennis de table', 'table tennis', 'bakelite', 'bakélite')):
                codes_prio = ['950611']
            elif any(w in contexte for w in ('tennis', 'wilson', 'babolat', 'head')):
                codes_prio = ['950651']
        # « sac à dos » -> 4202 92 (sacs à dos), pas 4202 11 (sacs à main).
        if nature in ('sac', 'valise') and any(w in contexte for w in ('à dos', 'a dos', 'backpack', 'sac à dos')):
            codes_prio = ['420292']
        # « lunettes de vue » (correctrices/optique, sans « soleil ») -> 9004.
        if nature == 'lunettes de soleil' and any(w in contexte for w in ('de vue', 'correctrices', 'correcteur', 'optique', 'vue')) and 'soleil' not in contexte:
            codes_prio = ['9004']
    result = {
        'statut': 'impossible',
        'principe': "Le moteur tarifaire classe à partir des faits identifiés; "
                    "le résultat est une proposition, la décision reste à l'utilisateur (§29).",
        'base_version': base.get('version'),
        'base_source': base.get('source'),
        'date_validite': base.get('date_validite'),
        'famille': None,
        'candidats': [],
        'questions': [],
        'informations_manquantes': [],
    }
    # V3.9.7 : code TARIC suggéré par l'identification (candidat catalogue
    # dominant) -> candidat prioritaire, sans jamais « confirmer » (§29).
    code_hint = re.sub(r'\s+', '', str((produit or {}).get('code_taric_suggere') or ''))
    if code_hint:
        from server.tariff.search import _index
        codes_db, _, _ = _index()
        # code_hint est un code CN8 (ex. 6403 51 00) : s'il n'a pas d'entrée
        # TARIC10 exacte, on retombe sur ses subdivisions (préfixe CN6).
        matches = [c for c in codes_db if c['code10'].startswith(code_hint[:8])]
        if not matches and len(code_hint) >= 6:
            matches = [c for c in codes_db if c['code10'].startswith(code_hint[:6])]
        if matches:
            c = matches[0]
            result['statut'] = 'candidat_dominant'
            result['famille'] = nature or None
            result['candidats'] = [{
                'code': c['code'], 'code10': c['code10'], 'designation': c['designation'],
                'confiance': 0.85,
                'raisons': [f"code TARIC {c['code']} associé au produit identifié (catalogue) — proposition, décision à l'utilisateur (§29)"],
                'taux_indicatif_droits': f"{c['taux_pays_tiers']:.3f}" if c['taux_pays_tiers'] is not None else None,
                'statut': 'propose',
            }]
            result['raison'] = 'code TARIC du catalogue pour le produit identifié'
            return result
    if codes_prio and question_concurrence:
        # Concurrence explicite : deux positions que les preuves ne permettent
        # pas de départager sont posées à égalité, avec la question qui tranche.
        # On ne passe pas par le scoring : le code appelé (8517 62) ne cite pas
        # le mot « montre », il serait écarté du champ faute de correspondance.
        from server.tariff.search import _index
        codes_db, _, _ = _index()
        par_code10 = {c['code10']: c for c in codes_db}
        candidats_directs = []
        for prefixe in codes_prio:
            c = par_code10.get(prefixe.ljust(10, '0')) or next(
                (x for x in codes_db if x['code10'].startswith(prefixe)), None)
            if c is None:
                continue
            candidats_directs.append({
                'code': c['code'], 'code10': c['code10'],
                'designation': c['designation'],
                'confiance': 0.55,
                'raisons': [f'position concurrente pour « {nature} » : le critère '
                            f'« {question_concurrence["champ"]} » n\'est pas observé'],
                'taux_indicatif_droits': f"{c['taux_pays_tiers']:.3f}" if c['taux_pays_tiers'] is not None else None,
                'statut': 'propose',
            })
        if candidats_directs:
            preuves = [nature, caption] + list(ocr_text or [])
            candidats_directs, questions_profondeur = plafonner(candidats_directs, preuves)
            # Le critère peut être dans les preuves (« appel direct », « eSIM ») :
            # inutile de poser la question quand la réponse est écrite.
            communication = any(
                w in contexte for w in ('appel', 'appels', 'esim', 'carte sim', 'gsm',
                                        'cellulaire', 'cellular', '4g', '5g'))
            if communication:
                for c in candidats_directs:
                    if c['code10'].startswith('851762'):
                        c['confiance'] = 0.60
                        c['raisons'] = list(c.get('raisons') or []) + [
                            'la montre émet et reçoit des appels de façon autonome (preuves)']
                    elif c['code10'].startswith('910212'):
                        c['confiance'] = 0.45
                candidats_directs.sort(key=lambda c: -float(c.get('confiance') or 0))
            result['statut'] = 'candidat_dominant' if communication else 'candidats_a_departager'
            result['candidats'] = candidats_directs[:5]
            result['famille'] = nature
            result['raison'] = f'objet détecté « {nature} », deux positions concurrentes'
            if communication:
                result['questions'] = questions_profondeur
            else:
                result['questions'] = [question_concurrence] + questions_profondeur
                result['informations_manquantes'] = [question_concurrence['champ']]
            conforter(result['candidats'], preuves)
            return result
    if codes_prio:
        # V3.9.3 : mapping direct vers des codes TARIC prioritaires (déterministe,
        # sans faux positifs) — il prime même quand une famille existe, car la
        # désambiguïsation contextuelle (codes_prio) a été calculée avant.
        # V3.10.12 : le mapping délimite le CHAMP, il ne décide plus de l'ordre.
        # Trier les codes du champ par ordre alphabétique proposait le premier
        # venu (« ballon » -> 9506 11 10 « Skis de fond ») ; c'est le scoring par
        # désignation du moteur qui ordonne désormais à l'intérieur du champ.
        from server.tariff.search import _index, rechercher_dans
        codes_db, _, _ = _index()
        trouve = rechercher_dans([nature, caption] + list(ocr_text or []), codes_prio, limite=5)
        candidats_directs = trouve.get('candidats') or []
        if candidats_directs:
            for c in candidats_directs:
                c['raisons'] = list(c.get('raisons') or []) + [
                    f'objet détecté « {nature} » -> chapitre {codes_prio[0]}']
        else:
            # Aucun mot des preuves ne rencontre le champ : on garde la liste du
            # champ (le mapping reste une preuve) sans prétendre à un ordre.
            for c in codes_db:
                if any(c['code10'].startswith(p) for p in codes_prio):
                    candidats_directs.append({
                        'code': c['code'], 'code10': c['code10'],
                        'designation': c['designation'],
                        'confiance': 0.70,
                        'raisons': [f'objet détecté « {nature} » -> chapitre {codes_prio[0]}'],
                        'taux_indicatif_droits': f"{c['taux_pays_tiers']:.3f}" if c['taux_pays_tiers'] is not None else None,
                        'statut': 'propose',
                    })
            candidats_directs.sort(key=lambda x: (-x['confiance'], x['code']))
        if candidats_directs:
            preuves = [nature, caption] + list(ocr_text or []) + [
                str(produit.get('caracteristiques') or ''),
                str(produit.get('matiere_composition') or ''),
                str(produit.get('usage_fonction') or '')]
            # V3.10.12 : même garde-fou de profondeur que sur la recherche par
            # désignation — un code TARIC dont la clause terminale (origine,
            # destination, procédé, matière) n'est pas attestée n'est pas
            # proposé ; la position l'est à sa place.
            candidats_directs, questions_profondeur = plafonner(candidats_directs, preuves)
            result['statut'] = 'candidats_a_departager'
            result['candidats'] = candidats_directs[:5]
            result['famille'] = nature
            if question_concurrence:
                result['questions'] = [question_concurrence] + questions_profondeur
                result['informations_manquantes'] = [question_concurrence['champ']]
            result['raison'] = f'objet détecté « {nature} », chapitre tarifaire {codes_prio[0]}'
            if not question_concurrence:
                result['questions'] = questions_profondeur
            conforter(result['candidats'], preuves)
            _assurer_question_de_departage(result)
            return result
    if not family:
        # Aucune famille codée ne correspond : essai par désignation dans la
        # nomenclature officielle (§9 : proposer des candidats plutôt que
        # d'abandonner) — preuve faible, à départager par l'utilisateur (§29).
        result['raison'] = 'nature de la marchandise inconnue ou hors familles couvertes par la base'
        # Si la nature (objet) est vide, on nettoie la légende pour extraire les
        # mots-clés utiles (évite que "Cette image montre un logo..." pollue la
        # recherche par désignation avec des mots comme "blanc" -> chocolat blanc).
        if nature:
            nature_txt = nature
            caption_txt = caption
        else:
            nature_txt = _mots_cles_legende(caption)
            caption_txt = caption  # légende BRUTE : l'embedding sémantique (V3.9.6)
            # préfère la phrase complète ; les descripteurs sont filtrés par stopwords
        texts = [nature_txt,
                 str(produit.get('caracteristiques') or []),
                 str(produit.get('matiere_composition') or ''),
                 str(produit.get('usage_fonction') or ''),
                 caption_txt] + list(ocr_text or [])
        recherche = rechercher(texts)
        if recherche['candidats']:
            result['statut'] = 'candidats_a_departager'
            # V3.10.12 : la recherche par désignation propose des codes CN8/TARIC
            # dont la fraction terminale dépend souvent d'un critère absent des
            # preuves (« destinés à des aéronefs civils »). On ne descend que si
            # le critère est attesté, sinon la proposition reste la position.
            candidats, questions_profondeur = plafonner(
                recherche['candidats'], texts, recherche.get('source', ''))
            result['candidats'] = candidats
            result['recherche'] = recherche.get('source', 'designation')
            conforter(result['candidats'], texts)
            result['questions'] = [{'champ': 'nature',
                                   'question': 'Quelle est la nature précise de la marchandise ?',
                                   'impact': "confirme ou écarte les positions trouvées par recherche "
                                             'de désignation dans la nomenclature officielle'}] + questions_profondeur
            result['informations_manquantes'] = ['nature précise de la marchandise '
                                                 '(candidats issus d\'une recherche par désignation)']
        else:
            result['informations_manquantes'] = ['nature de la marchandise (aucune famille tarifaire ne peut être proposée sans elle)']
            if recherche.get('raison'):
                result['raison'] += ' ; ' + recherche['raison']
        return result

    result['famille'] = family_key
    discriminant = family['discriminant']
    texts = [caption] + list(ocr_text or []) + [str(produit.get('caracteristiques') or [])] \
        + [str(produit.get('matiere_composition') or '')] + [str(produit.get('usage_fonction') or '')]
    value = _detect_discriminator(discriminant, texts)

    cands = []
    for entry in family['codes']:
        score, raison = 0.30, 'nature de la marchandise cohérente avec cette position'
        if value and entry.get(discriminant) == value:
            score += 0.45
            raison = f'{discriminant} = « {value} », détecté dans les preuves'
        elif value and entry.get(discriminant):
            score -= 0.05
        cands.append({
            'code': entry['code'],
            'code10': entry.get('code10'),
            'designation': entry['designation'],
            'confiance': round(max(0.0, min(0.9, score)), 2),
            'raisons': [raison],
            'taux_indicatif_droits': entry.get('taux_indicatif_droits'),
            'notes': entry.get('notes'),
            'statut': 'propose',
        })
    cands.sort(key=lambda c: (-c['confiance'], c['code']))

    result['candidats'] = cands
    # Niveau 3 de preuve : les RTC (décisions contraignantes) confortent les
    # candidats couverts par un RTC à la description similaire (§29 : confort,
    # jamais classement automatique). La nature fait partie des textes du
    # recoupement (elle porte l'essentiel du vocabulaire du bien).
    conforter(cands, [nature] + texts)
    if not value:
        # §11 + §31.3 : on n'invente pas, on demande le critère qui départage.
        question_text = family.get(f'question_{discriminant}') or f"Quelle est la valeur de « {discriminant} » ?"
        result['questions'] = [{'champ': discriminant, 'question': question_text,
                               'impact': 'permet de choisir entre les positions ' + ', '.join(c['code'] for c in cands)}]
        result['informations_manquantes'] = [discriminant]
        result['statut'] = 'candidats_a_departager'
    elif len(cands) >= 2 and cands[0]['confiance'] == cands[1]['confiance']:
        # Égalité parfaite : le discriminant identifié ne suffit pas à départager
        # les positions (ex. remontage automatique avec boîte précieuse => 9101
        # vs non précieuse => 9102). On demande le critère supplémentaire plutôt
        # que de trancher (§9 : candidats multiples, §29 : décision à l'utilisateur).
        codes = ', '.join(c['code'] for c in cands if c['confiance'] == cands[0]['confiance'])
        result['questions'] = [{'champ': 'criteres_complementaires',
                               'question': f"Plusieurs positions correspondent aux faits identifiés ({codes}) ; "
                                           "quel critère supplémentaire permet de les départager (examinez leurs désignations officielles) ?",
                               'impact': 'choix entre les positions ' + codes}]
        result['informations_manquantes'] = ['critère de départage entre les positions ' + codes]
        result['statut'] = 'candidats_a_departager'
    else:
        result['statut'] = 'candidat_dominant'
        result['informations_manquantes'] = []
    return result
