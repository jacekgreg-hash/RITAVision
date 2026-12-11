"""Import des sources tarifaires dans la base — IDEMPOTENT.

Réexécuter un import ne crée aucun doublon (fusion sur clés naturelles).

Usage :
    python -m sources_tarifaires.import_sources init-sources
    python -m sources_tarifaires.import_sources nomenclature --fichier data/nomenclature_eurlex.json
    python -m sources_tarifaires.import_sources taric --fichier data/taric.json
    python -m sources_tarifaires.import_sources ebti --requete "chaussure de sport" --pays CN
    python -m sources_tarifaires.import_sources ebti --fichier data/ebti_cache.json
    python -m sources_tarifaires.import_sources depuis-tarif --dossier data/tariff

Formats JSON attendus (listes d'objets) :
- nomenclature : [{code, libelle, niveau, code_parent?, date_debut_application?, date_fin_application?}]
- taric        : [{code_nomenclature, type_mesure, taux?, date_debut?, date_fin?}]
- ebti         : [{type, numero, description_produit, code_nomenclature?, justification?,
                   date_emission?, date_expiration?, est_actif?}]
Les dates sont des chaînes ISO 'YYYY-MM-DD'.

`depuis-tarif` fait l'inverse : il convertit l'extraction TARIC locale
(nomenclature FR, notes NENC, RTC/EBTI, mesures) sans aucun accès réseau —
voir `sources_tarifaires/import_tarif_local.py`.
"""
import argparse
import json
import sys
from datetime import date

import requests

from . import config, import_tarif_local
from .db import get_session, init_db
from .models import AvisClassement, MesureTaric, Nomenclature, Source, SOURCES_DEFAUT
from .validite import parse_date


def _parse_date_ou_none(v):
    return parse_date(v) if v not in (None, '') else None


def _charger_json(fichier: str) -> list[dict]:
    with open(fichier, encoding='utf-8') as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get('items') or data.get('results') or [data]
    return data


def import_sources_defaut(session) -> int:
    """Seed des 4 sources de référence (TARIC, EUR-Lex, EBTI, web) — idempotent."""
    n = 0
    for s in SOURCES_DEFAUT:
        existe = session.query(Source).filter_by(nom=s['nom']).one_or_none()
        if existe is None:
            session.add(Source(**s))
            n += 1
        else:
            existe.poids_juridique = s['poids_juridique']
            existe.url_origine = s['url_origine']
    session.commit()
    return n


def import_nomenclature(session, fichier: str) -> int:
    """Charge la nomenclature consolidée EUR-Lex. Idempotent sur la PK `code`."""
    lignes = _charger_json(fichier)
    n = 0
    for row in lignes:
        code = str(row['code']).strip()
        existe = session.get(Nomenclature, code)
        valeurs = {
            'libelle': row.get('libelle', ''),
            'niveau': row.get('niveau', ''),
            'code_parent': str(row['code_parent']).strip() if row.get('code_parent') else None,
            'date_debut_application': _parse_date_ou_none(row.get('date_debut_application')),
            'date_fin_application': _parse_date_ou_none(row.get('date_fin_application')),
        }
        if existe is None:
            session.add(Nomenclature(code=code, **valeurs))
            n += 1
        else:
            for k, v in valeurs.items():
                setattr(existe, k, v)
    session.commit()
    return n


def import_taric(session, fichier: str) -> int:
    """Charge les mesures TARIC (fichier TARIC converti en JSON). Idempotent sur (code, type, date_debut)."""
    lignes = _charger_json(fichier)
    n = 0
    for row in lignes:
        existe = (
            session.query(MesureTaric)
            .filter_by(
                code_nomenclature=str(row['code_nomenclature']).strip(),
                type_mesure=row['type_mesure'],
                date_debut=_parse_date_ou_none(row.get('date_debut')),
            )
            .one_or_none()
        )
        valeurs = {
            'taux': row.get('taux'),
            'date_fin': _parse_date_ou_none(row.get('date_fin')),
        }
        if existe is None:
            session.add(MesureTaric(
                code_nomenclature=str(row['code_nomenclature']).strip(),
                type_mesure=row['type_mesure'],
                date_debut=_parse_date_ou_none(row.get('date_debut')),
                **valeurs,
            ))
            n += 1
        else:
            for k, v in valeurs.items():
                setattr(existe, k, v)
    session.commit()
    return n


def import_ebti_fichier(session, fichier: str) -> int:
    """Charge des avis EBTI depuis un fichier JSON (cache local). Idempotent sur (type, numero)."""
    return _import_ebti_lignes(session, _charger_json(fichier), en_cache=True)


def import_ebti_api(session, requete: str, pays: str | None = None) -> dict:
    """Interroge l'API EBTI puis met en cache les avis reçus.

    En cas d'indisponibilité réseau, retombe sur le cache local (en_cache=True).
    """
    try:
        r = requests.get(
            config.EBTI_API_URL,
            params={'q': requete, 'pays': pays or ''},
            timeout=config.EBTI_API_TIMEOUT_S,
            headers={'Accept': 'application/json'},
        )
        r.raise_for_status()
        lignes = r.json()
        if isinstance(lignes, dict):
            lignes = lignes.get('results') or lignes.get('avis') or []
        return {'statut': 'ok', 'nb_importes': _import_ebti_lignes(session, lignes, en_cache=True),
                'source': 'api'}
    except Exception as exc:
        cache = session.query(AvisClassement).filter_by(en_cache=True).count()
        return {'statut': 'cache', 'raison': f'{type(exc).__name__}: {exc}', 'nb_en_cache': cache}


def _import_ebti_lignes(session, lignes: list[dict], en_cache: bool) -> int:
    source = session.query(Source).filter_by(nom='EBTI').one_or_none()
    if source is None:
        raise RuntimeError("Source 'EBTI' absente — lancer d'abord `init-sources`.")
    n = 0
    for row in lignes:
        type_avis = row.get('type', 'BTI')
        numero = str(row.get('numero', '')).strip()
        if not numero:
            continue
        existe = session.query(AvisClassement).filter_by(type=type_avis, numero=numero).one_or_none()
        valeurs = {
            'description_produit': row.get('description_produit', ''),
            'code_nomenclature': str(row['code_nomenclature']).strip() if row.get('code_nomenclature') else None,
            'justification': row.get('justification'),
            'date_emission': _parse_date_ou_none(row.get('date_emission')),
            'date_expiration': _parse_date_ou_none(row.get('date_expiration')),
            'est_actif': bool(row.get('est_actif', True)),
            'en_cache': en_cache,
            'source_id': source.id,
        }
        if existe is None:
            session.add(AvisClassement(type=type_avis, numero=numero, **valeurs))
            n += 1
        else:
            for k, v in valeurs.items():
                setattr(existe, k, v)
    session.commit()
    return n


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Import idempotent des sources tarifaires')
    sub = parser.add_subparsers(dest='commande', required=True)
    sub.add_parser('init-sources', help='seed des sources TARIC/EUR-Lex/EBTI/web')
    p_nomen = sub.add_parser('nomenclature', help='nomenclature consolidée EUR-Lex (JSON)')
    p_nomen.add_argument('--fichier', required=True)
    p_taric = sub.add_parser('taric', help='mesures TARIC (JSON)')
    p_taric.add_argument('--fichier', required=True)
    p_ebti = sub.add_parser('ebti', help='avis EBTI (API ou fichier cache)')
    p_ebti.add_argument('--requete', help='texte de recherche pour l\'API EBTI')
    p_ebti.add_argument('--pays', help='pays d\'émission (ex. CN)')
    p_ebti.add_argument('--fichier', help='fichier JSON cache EBTI (hors ligne)')
    p_local = sub.add_parser('depuis-tarif', help="conversion de l'extraction TARIC locale (hors ligne)")
    p_local.add_argument('--dossier', default='data/tariff',
                         help='dossier de l\'extraction TARIC (défaut : data/tariff)')
    args = parser.parse_args(argv)

    init_db()
    session = get_session()
    try:
        if args.commande == 'init-sources':
            print(f'sources ajoutées: {import_sources_defaut(session)}')
        elif args.commande == 'nomenclature':
            print(f'nomenclatures ajoutées: {import_nomenclature(session, args.fichier)}')
        elif args.commande == 'taric':
            print(f'mesures ajoutées: {import_taric(session, args.fichier)}')
        elif args.commande == 'ebti':
            if args.fichier:
                print(f'avis EBTI ajoutés (fichier): {import_ebti_fichier(session, args.fichier)}')
            elif args.requete:
                print(import_ebti_api(session, args.requete, args.pays))
            else:
                parser.error('ebti: --requete ou --fichier requis')
        elif args.commande == 'depuis-tarif':
            import_sources_defaut(session)
            for etape, compteurs in import_tarif_local.importer_depuis_tarif(
                    session, args.dossier).items():
                print(f'{etape}: {compteurs}')
    finally:
        session.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
