"""Filtre de validité temporelle — FONCTION UNIQUE et centralisée.

Toute requête sur les tables de sources_tarifaires DOIT passer par
`filtrer_par_validite` : une ligne est retenue uniquement si sa période de
validité couvre la date d'opération fournie.

Convention :
- colonne de début NULL  -> la ligne est applicable depuis toujours ;
- colonne de fin NULL     -> la ligne n'a pas de fin de validité.
"""
from datetime import date, datetime

from sqlalchemy import or_


def parse_date(v) -> date:
    """Accepte une date, une datetime ou une chaîne ISO 'YYYY-MM-DD'."""
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    return date.fromisoformat(str(v).strip())


def filtre_validite(query, date_operation, colonne_debut, colonne_fin):
    """Filtre centralisé : ne garde que les lignes dont la période couvre `date_operation`.

    Paramètres :
    - query           : requête SQLAlchemy à filtrer ;
    - date_operation  : date de l'opération (date ou chaîne ISO) ;
    - colonne_debut   : colonne Date de début de validité ;
    - colonne_fin     : colonne Date de fin de validité (NULL = sans fin).
    """
    d = parse_date(date_operation)
    return query.filter(
        or_(colonne_debut.is_(None), colonne_debut <= d),
        or_(colonne_fin.is_(None), colonne_fin >= d),
    )
