"""Service FastAPI « sources tarifaires » : preuves de classement pondérées.

`rechercher_preuves(produit, description, date_operation)` renvoie les textes
normatifs, nomenclatures candidates et avis de classement applicables à la
date d'opération, chacun avec son poids_juridique et sa source — au format
JSON directement consommable par le module de fusion de preuves existant
(server/fusion/engine.py consomme des dictionnaires JSON).

Le routeur peut être monté dans l'app existante SANS toucher aux moteurs :
    from sources_tarifaires.service import router as sources_router
    app.include_router(sources_router)
"""
import json
import math
import re
from datetime import date
from functools import lru_cache

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import or_

from server.tariff.lexique import descripteurs_normalises

from .db import get_session, init_db
from .models import AvisClassement, Nomenclature, Source, TexteNormatif
from .validite import filtre_validite, parse_date

router = APIRouter(prefix='/api/v1/sources-tarifaires', tags=['sources-tarifaires'])

# Nombre maximum de nomenclatures candidates retournées
MAX_CANDIDATS = 5
# Nombre maximum d'avis de classement retournés, et nombre de mots utiles
# devant recouper l'analyse : un seul mot commun (« sport », « acier ») ne dit
# pas que le RTC décrit le même bien (même seuil que server/tariff/rti.py).
MAX_AVIS = 5
RECOUPEMENT_MIN = 2
# Poids des mots de l'objet détecté dans la requête : c'est la marchandise
# elle-même (« marteau »), alors que la description ne donne que des
# qualificatifs (« à manche en bois ») qui n'ont pas la même valeur de
# classement. Sans ce poids, une position « manches d'outils » l'emporte sur
# les marteaux.
POIDS_OBJET = 3
# Confiance maximale d'un code obtenu par rapprochement de mots (cf.
# preuves_pour_fusion) : elle propose un classement, elle ne l'établit pas.
CONFIANCE_RAPPROCHEMENT = 0.45

# Mots de liaison sans valeur douanière. On n'importe PAS les STOPWORDS de
# server/tariff/search.py : ils écartent des noms de produits (« montre » est
# un mot de légende là-bas, une marchandise ici). En revanche les descripteurs
# de légende (couleurs, mesures, formes) sont partagés via le lexique unique.
_STOPWORDS = {
    'le', 'la', 'les', 'de', 'des', 'du', 'une', 'un', 'et', 'ou', 'en', 'pour',
    'avec', 'sans', 'sur', 'au', 'aux', 'ce', 'cet', 'cette', 'son', 'sa', 'ses',
} | descripteurs_normalises()

# Table de repli des accents (NFD par mot coûtait ~10 s sur les 36 000 textes
# de la base réelle ; `str.translate` est une simple lecture de table).
_SANS_ACCENT = str.maketrans({
    'à': 'a', 'â': 'a', 'ä': 'a', 'á': 'a', 'ã': 'a', 'å': 'a',
    'ç': 'c', 'é': 'e', 'è': 'e', 'ê': 'e', 'ë': 'e', 'í': 'i', 'ì': 'i',
    'î': 'i', 'ï': 'i', 'ñ': 'n', 'ó': 'o', 'ò': 'o', 'ô': 'o', 'ö': 'o',
    'õ': 'o', 'ú': 'u', 'ù': 'u', 'û': 'u', 'ü': 'u', 'ý': 'y', 'ÿ': 'y',
    'œ': 'oe', 'æ': 'ae', 'ß': 'ss',
})


# Les caches portent sur le texte seul : replier les 36 000 textes de la base
# réelle coûterait sinon le prix du service à chaque analyse.
@lru_cache(maxsize=65536)
def _texte_plie(texte: str) -> str:
    """Texte en minuscules et sans accents, pour le préfiltre par sous-chaîne."""
    return (texte or '').lower().translate(_SANS_ACCENT)


@lru_cache(maxsize=65536)
def _tokens(texte: str) -> frozenset[str]:
    """Mots utiles normalisés : minuscules, sans accents, pluriel simplifié.

    La normalisation est indispensable des deux côtés de la comparaison : les
    désignations officielles disent « marteaux », la légende dit « marteau ».
    """
    mots = set()
    for brut in re.split(r'[^a-z0-9]+', _texte_plie(texte)):
        if len(brut) <= 2:
            continue
        # Pluriel français simplifié : le radical reste un préfixe du mot, ce
        # qui rend le préfiltre `_contient()` exact (aucun mot manqué).
        mot = brut[:-1] if len(brut) > 4 and brut[-1] in 'sx' else brut
        if mot not in _STOPWORDS:
            mots.add(mot)
    return frozenset(mots)


def _contient(plie: str, requete: frozenset[str]) -> bool:
    """Préfiltre bon marché : un mot recherché apparaît-il dans le texte ?

    La tokenisation de 19 000 descriptions EBTI coûtait ~8 s à la première
    analyse ; chercher les mots comme sous-chaînes du texte plié est immédiat
    et ne peut pas écarter un texte dont la tokenisation les trouverait (le
    radical est toujours un préfixe du mot d'origine).
    """
    return any(mot in plie for mot in requete)


def _source_poids(session, nom: str) -> tuple[str, int]:
    src = session.query(Source).filter_by(nom=nom).one_or_none()
    if src is None:
        return nom, 1
    return src.nom, src.poids_juridique


def rechercher_preuves(produit: str, description: str, date_operation, session=None) -> dict:
    """Preuves tarifaires applicables à une date d'opération donnée.

    Toute requête passe par `filtre_validite` (validite.py) : les lignes dont
    la période ne couvre pas `date_operation` sont exclues.
    """
    d = parse_date(date_operation)
    ferme = session is None
    if ferme:
        init_db()
        session = get_session()
    try:
        objet = _tokens(produit or '')
        requete = _tokens(f'{produit or ""} {description or ""}')

        # --- Nomenclatures candidates : validité + pertinence (chevauchement de tokens)
        # Requêtes de colonnes (pas d'objets ORM) : avec la base réelle
        # (18 000 codes) l'hydratation coûtait 450 ms par appel.
        nomenc_all = filtre_validite(
            session.query(Nomenclature.code, Nomenclature.libelle, Nomenclature.niveau,
                          Nomenclature.code_parent), d,
            Nomenclature.date_debut_application, Nomenclature.date_fin_application,
        ).all()
        # Préfiltre par sous-chaîne, puis tokenisation des seuls libellés
        # retenus : sans lui, la base réelle impose de découper 17 000 textes.
        retenus = [ligne for ligne in nomenc_all if _contient(_texte_plie(ligne[1]), requete)]
        tokens = {code: _tokens(libelle) for code, libelle, _n, _p in retenus}
        total = len(tokens) or 1
        frequence: dict[str, int] = {}
        for mots in tokens.values():
            for mot in mots:
                frequence[mot] = frequence.get(mot, 0) + 1
        scores = []
        for code, libelle, niveau, parent in retenus:
            communs = requete & tokens[code]
            if not communs:
                continue
            # Pondération par rareté : un mot présent dans des centaines de
            # désignations (« autres », « similaires », « produits ») ne
            # discrimine rien ; un mot rare est un vrai indice de classement.
            # Division par la racine du nombre de mots du libellé : une
            # désignation fourre-tout (« Outils et outillage à main ... non
            # dénommés ni compris ailleurs ... ») ne doit pas cumuler les mots
            # communs au détriment d'une position précise.
            rarete = sum(math.log(1 + total / frequence[mot]) * (POIDS_OBJET if mot in objet else 1)
                         for mot in communs)
            score = rarete / math.sqrt(len(tokens[code]))
            scores.append((score, code, libelle, niveau, parent))
        scores.sort(key=lambda x: (-x[0], x[1]))
        candidats = scores[:MAX_CANDIDATS]
        codes = [c[1] for c in candidats]
        source_nom, poids_nom = _source_poids(session, 'EUR-Lex')

        nomenclatures = [
            {
                'code': code, 'libelle': libelle, 'niveau': niveau,
                'code_parent': parent, 'score_pertinence': round(score, 2),
                'source': source_nom, 'poids_juridique': poids_nom,
            }
            for score, code, libelle, niveau, parent in candidats
        ]

        # --- Textes normatifs liés aux codes retenus et valides à la date
        q_textes = (
            session.query(TexteNormatif)
            .join(TexteNormatif.nomenclatures)
            .filter(Nomenclature.code.in_(codes) if codes else False)
        )
        q_textes = filtre_validite(
            q_textes, d,
            TexteNormatif.date_debut_application, TexteNormatif.date_fin_application,
        )
        textes = []
        for t in q_textes.all():
            textes.append({
                'id': t.id, 'type': t.type, 'contenu': t.contenu,
                'reference_officielle': t.reference_officielle,
                'codes': [n.code for n in t.nomenclatures],
                'source': t.source.nom, 'poids_juridique': t.source.poids_juridique,
            })

        # --- Avis de classement valides à la date, actifs, pertinents (code ou description)
        q_avis = (
            session.query(
                AvisClassement.id, AvisClassement.type, AvisClassement.numero,
                AvisClassement.description_produit, AvisClassement.code_nomenclature,
                AvisClassement.justification, AvisClassement.date_emission,
                AvisClassement.date_expiration, AvisClassement.en_cache,
                Source.nom, Source.poids_juridique,
            )
            .join(Source, AvisClassement.source_id == Source.id)
            .filter(AvisClassement.est_actif.is_(True))
        )
        q_avis = filtre_validite(q_avis, d, AvisClassement.date_emission, AvisClassement.date_expiration)
        pertinents = []
        for (id_, type_, numero, description_produit, code_nomenclature, justification,
             date_emission, date_expiration, en_cache, source, poids) in q_avis.all():
            couvert = bool(code_nomenclature) and code_nomenclature in codes
            # Même préfiltre que pour la nomenclature : la description d'un RTC
            # fait jusqu'à 2 000 caractères, on ne la découpe que si un mot de
            # l'analyse y figure réellement.
            communs = len(requete & _tokens(description_produit)) if (
                requete and _contient(_texte_plie(description_produit), requete)) else 0
            # Un avis couvrant un code candidat est pertinent ; sinon la
            # description doit recouper l'analyse sur au moins deux mots utiles.
            if couvert or communs >= RECOUPEMENT_MIN:
                pertinents.append(((not couvert, -communs, numero), {
                    'id': id_, 'type': type_, 'numero': numero,
                    'description_produit': description_produit,
                    'code_nomenclature': code_nomenclature,
                    'justification': justification,
                    'date_emission': date_emission.isoformat() if date_emission else None,
                    'date_expiration': date_expiration.isoformat() if date_expiration else None,
                    'en_cache': en_cache,
                    'source': source, 'poids_juridique': poids,
                }))
        pertinents.sort(key=lambda x: x[0])
        avis = [a for _, a in pertinents[:MAX_AVIS]]

        return {
            'date_operation': d.isoformat(),
            'produit': produit,
            'description': description,
            'nomenclatures': nomenclatures,
            'textes_normatifs': textes,
            'avis_classement': avis,
        }
    finally:
        if ferme:
            session.close()


@router.get('/preuves')
def preuves(
    produit: str = Query(..., description='Nom du produit'),
    description: str = Query('', description='Description libre'),
    date_operation: str = Query(..., description='Date de l\'opération, ISO YYYY-MM-DD'),
):
    """Preuves tarifaires applicables — JSON consommable par la fusion de preuves."""
    try:
        resultat = rechercher_preuves(produit, description, date_operation)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f'date_operation invalide: {exc}') from exc
    # Garde-fou : le contrat de sortie doit rester sérialisable en JSON
    json.dumps(resultat)
    return resultat


def preuves_pour_fusion(resultat: dict) -> list[dict]:
    """Adapte les preuves tarifaires au format Evidence de la fusion (§8).

    Chaque preuve est pondérée par le poids_juridique de sa source
    (1 = contraignant -> 0.90 ; 6 = indicatif -> 0.30). Le rôle « support »
    est réservé aux sources contraignantes (poids <= 3) ; au-delà, la preuve
    est « faible » : elle informe, elle ne confirme pas (§29).

    La confiance dépend aussi de la MÉTHODE, pas seulement de la source : une
    nomenclature candidate est proposée par recouvrement de mots, et sur un
    banc de 10 produits courants le premier candidat est faux 6 fois sur 10.
    Ce code reste donc une preuve faible tant qu'un RTC ne le couvre pas
    précisément — sinon une erreur de rapprochement entrerait dans la fusion
    avec la confiance d'un texte officiel.
    """
    def confiance(poids: int) -> float:
        # Plafond à 0.90 : même une source contraignante reste une preuve,
        # jamais une certitude (§29).
        return round(max(0.30, 0.90 - 0.15 * (max(1, min(6, poids)) - 1)), 2)

    # Codes couverts par un RTC : seule corroboration retenue, car un RTC
    # tranche le classement d'un bien précis. Une note explicative documente
    # une position et ses sous-positions, elle ne classe pas l'article.
    appuyes = {
        a.get('code_nomenclature') for a in resultat.get('avis_classement') or []
        if a.get('code_nomenclature') and int(a.get('poids_juridique') or 6) <= 3
    }

    preuves = []
    for n in resultat.get('nomenclatures') or []:
        poids = int(n.get('poids_juridique') or 6)
        appuye = n.get('code') in appuyes
        preuves.append({
            'source': f"sources_tarifaires:{n.get('source')}",
            'field': 'classement',
            'value': f"{n.get('code')} {n.get('libelle') or ''}".strip(),
            'confidence': confiance(poids) if appuye
            else min(confiance(poids), CONFIANCE_RAPPROCHEMENT),
            'role': 'support' if appuye and poids <= 3 else 'faible',
        })
    for t in resultat.get('textes_normatifs') or []:
        preuves.append({
            'source': f"sources_tarifaires:{t.get('source')}",
            'field': 'texte_normatif',
            'value': (t.get('reference_officielle') or t.get('type') or '')[:200],
            'confidence': confiance(int(t.get('poids_juridique') or 6)),
            'role': 'support' if int(t.get('poids_juridique') or 6) <= 3 else 'faible',
        })
    codes_candidats = {n.get('code') for n in resultat.get('nomenclatures') or []}
    for a in resultat.get('avis_classement') or []:
        poids = int(a.get('poids_juridique') or 6)
        # Même distinction : un RTC rattaché au code candidat tranche ce
        # classement ; un RTC retenu parce que sa description recoupe deux mots
        # de l'analyse ne dit rien du code proposé.
        sur_code = a.get('code_nomenclature') in codes_candidats
        preuves.append({
            'source': f"sources_tarifaires:{a.get('source')}",
            'field': 'avis_classement',
            'value': f"{a.get('numero')} {a.get('code_nomenclature') or ''}".strip(),
            'confidence': confiance(poids) if sur_code
            else min(confiance(poids), CONFIANCE_RAPPROCHEMENT),
            'role': 'support' if sur_code and poids <= 3 else 'faible',
        })
    return preuves
