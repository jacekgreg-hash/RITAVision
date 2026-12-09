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
import re
from datetime import date

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import or_

from .db import get_session, init_db
from .models import AvisClassement, Nomenclature, Source, TexteNormatif
from .validite import filtre_validite, parse_date

router = APIRouter(prefix='/api/v1/sources-tarifaires', tags=['sources-tarifaires'])

# Nombre maximum de nomenclatures candidates retournées
MAX_CANDIDATS = 5

_STOPWORDS = {
    'le', 'la', 'les', 'de', 'des', 'du', 'une', 'un', 'et', 'ou', 'en', 'pour',
    'avec', 'sans', 'sur', 'au', 'aux', 'ce', 'cet', 'cette', 'son', 'sa', 'ses',
}


def _tokens(texte: str) -> set[str]:
    return {t for t in re.split(r'[^a-zàâäéèêëîïôöùûüç0-9]+', (texte or '').lower()) if len(t) > 2 and t not in _STOPWORDS}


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
        requete = _tokens(f'{produit or ""} {description or ""}')

        # --- Nomenclatures candidates : validité + pertinence (chevauchement de tokens)
        nomenc_all = filtre_validite(
            session.query(Nomenclature), d,
            Nomenclature.date_debut_application, Nomenclature.date_fin_application,
        ).all()
        scores = []
        for n in nomenc_all:
            hits = len(requete & _tokens(n.libelle))
            if hits:
                scores.append((hits, n))
        scores.sort(key=lambda x: (-x[0], x[1].code))
        candidats = scores[:MAX_CANDIDATS]
        codes = [n.code for _, n in candidats]
        source_nom, poids_nom = _source_poids(session, 'EUR-Lex')

        nomenclatures = [
            {
                'code': n.code, 'libelle': n.libelle, 'niveau': n.niveau,
                'code_parent': n.code_parent, 'score_pertinence': hits,
                'source': source_nom, 'poids_juridique': poids_nom,
            }
            for hits, n in candidats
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
        q_avis = session.query(AvisClassement).filter(AvisClassement.est_actif.is_(True))
        q_avis = filtre_validite(q_avis, d, AvisClassement.date_emission, AvisClassement.date_expiration)
        avis = []
        for a in q_avis.all():
            pertinent = (a.code_nomenclature in codes) if codes else False
            if not pertinent and requete:
                pertinent = bool(requete & _tokens(a.description_produit)) and len(requete & _tokens(a.description_produit)) >= 1
            if pertinent:
                avis.append({
                    'id': a.id, 'type': a.type, 'numero': a.numero,
                    'description_produit': a.description_produit,
                    'code_nomenclature': a.code_nomenclature,
                    'justification': a.justification,
                    'date_emission': a.date_emission.isoformat() if a.date_emission else None,
                    'date_expiration': a.date_expiration.isoformat() if a.date_expiration else None,
                    'en_cache': a.en_cache,
                    'source': a.source.nom, 'poids_juridique': a.source.poids_juridique,
                })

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
    """
    def confiance(poids: int) -> float:
        # Plafond à 0.90 : même une source contraignante reste une preuve,
        # jamais une certitude (§29).
        return round(max(0.30, 0.90 - 0.15 * (max(1, min(6, poids)) - 1)), 2)

    preuves = []
    for n in resultat.get('nomenclatures') or []:
        preuves.append({
            'source': f"sources_tarifaires:{n.get('source')}",
            'field': 'classement',
            'value': f"{n.get('code')} {n.get('libelle') or ''}".strip(),
            'confidence': confiance(int(n.get('poids_juridique') or 6)),
            'role': 'support' if int(n.get('poids_juridique') or 6) <= 3 else 'faible',
        })
    for t in resultat.get('textes_normatifs') or []:
        preuves.append({
            'source': f"sources_tarifaires:{t.get('source')}",
            'field': 'texte_normatif',
            'value': (t.get('reference_officielle') or t.get('type') or '')[:200],
            'confidence': confiance(int(t.get('poids_juridique') or 6)),
            'role': 'support' if int(t.get('poids_juridique') or 6) <= 3 else 'faible',
        })
    for a in resultat.get('avis_classement') or []:
        preuves.append({
            'source': f"sources_tarifaires:{a.get('source')}",
            'field': 'avis_classement',
            'value': f"{a.get('numero')} {a.get('code_nomenclature') or ''}".strip(),
            'confidence': confiance(int(a.get('poids_juridique') or 6)),
            'role': 'support' if int(a.get('poids_juridique') or 6) <= 3 else 'faible',
        })
    return preuves
