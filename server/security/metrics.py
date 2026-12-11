"""Métriques d'exploitation au format Prometheus — §9.1, backlog V3.9.0.

Pas de dépendance `prometheus_client` : le format d'exposition texte tient en
quelques lignes et le dépôt reste stdlib-first (cf. `rate_limit.py`). Les
compteurs vivent en mémoire, protégés par un verrou, et sont exposés sur
`/metrics`.

Cardinalité bornée : l'étiquette `path` porte le **chemin de route**
(`/api/v1/history/{analysis_id}`), jamais l'URL brute. Une URL arbitraire tombe
dans la série `autre`, donc un client ne peut pas faire exploser le nombre de
séries en inventant des chemins.

Le middleware doit être branché le plus à l'extérieur : il compte alors aussi
les réponses produites par les autres middlewares (429 limitation de débit,
401/403 authentification).
"""
import os
import time
from collections import defaultdict
from threading import Lock
from typing import Callable

from fastapi import Request
from fastapi.responses import PlainTextResponse

# Verrou unique : les incréments sont courts, un verrou global suffit et évite
# de sérialiser les requêtes sur plusieurs verrous.
_verrou = Lock()
_debut = time.monotonic()

# (méthode, chemin de route, statut) -> nombre de requêtes
_requetes: dict[tuple[str, str, int], int] = defaultdict(int)
# chemin de route -> durée cumulée (s) et nombre de mesures
_duree_somme: dict[str, float] = defaultdict(float)
_duree_nombre: dict[str, int] = defaultdict(int)

CHEMIN_INCONNU = 'autre'


def chemin_de_route(request: Request) -> str:
    """Chemin de route associé à la requête (ou `autre` si aucun route n'a matché).

    Une requête rejetée par un middleware (429 limitation de débit, 401/403
    authentification) n'est jamais routée : `scope['route']` reste vide. On
    retrouve alors le gabarit en confrontant le scope aux routes déclarées, pour
    qu'un rejet reste attribuable à sa route dans les tableaux de bord.
    """
    chemin = getattr(request.scope.get('route'), 'path', None)
    if chemin:
        return chemin
    from starlette.routing import Match
    for candidate in getattr(request.app.router, 'routes', []):
        try:
            match, _ = candidate.matches(request.scope)
        except Exception:
            continue
        if match is not Match.NONE:
            chemin = getattr(candidate, 'path', None)
            if chemin:
                return chemin
    return CHEMIN_INCONNU


def enregistrer(methode: str, chemin: str, statut: int, duree: float) -> None:
    """Comptabilise une requête traitée."""
    with _verrou:
        _requetes[(methode, chemin, statut)] += 1
        _duree_somme[chemin] += duree
        _duree_nombre[chemin] += 1


def reinitialiser() -> None:
    """Remet les compteurs à zéro (isole les tests)."""
    global _debut
    with _verrou:
        _requetes.clear()
        _duree_somme.clear()
        _duree_nombre.clear()
        _debut = time.monotonic()


class MetricsMiddleware:
    """Compte les requêtes et leur durée, puis laisse passer.

    Ne lève jamais : une panne de comptage ne doit pas casser une analyse.
    """

    def __init__(self, app=None):
        self.app = app

    async def __call__(self, request: Request, call_next: Callable):
        depart = time.monotonic()
        try:
            response = await call_next(request)
        except Exception:
            enregistrer(request.method, chemin_de_route(request), 500,
                        time.monotonic() - depart)
            raise
        enregistrer(request.method, chemin_de_route(request), response.status_code,
                    time.monotonic() - depart)
        return response


def rendre_prometheus() -> str:
    """Rend les compteurs au format d'exposition Prometheus (text/plain 0.0.4)."""
    from server.security.auth import AUTH_ENABLED
    from server.security.logging import LOG_ACCESS_ENABLED
    from server.security.rate_limit import RATE_LIMIT, RATE_LIMIT_CLE, get_rejets

    lignes = [
        '# HELP rita_requetes_total Requêtes HTTP traitées, par méthode, route et statut.',
        '# TYPE rita_requetes_total counter',
    ]
    with _verrou:
        for (methode, chemin, statut), nombre in sorted(_requetes.items()):
            lignes.append(
                f'rita_requetes_total{{method="{methode}",path="{chemin}",status="{statut}"}} {nombre}'
            )
        lignes += [
            '# HELP rita_duree_requete_secondes Durée cumulée des requêtes HTTP.',
            '# TYPE rita_duree_requete_secondes summary',
        ]
        for chemin in sorted(_duree_somme):
            lignes.append(f'rita_duree_requete_secondes_sum{{path="{chemin}"}} {_duree_somme[chemin]:.6f}')
            lignes.append(f'rita_duree_requete_secondes_count{{path="{chemin}"}} {_duree_nombre[chemin]}')
        lignes.append(f'rita_uptime_secondes {time.monotonic() - _debut:.3f}')

    # Posture de sécurité : permet d'alerter si une instance de production
    # tourne sans authentification (cf. avertissement au démarrage).
    lignes += [
        '# HELP rita_authentification_active Authentification par clé API activée (1) ou non (0).',
        '# TYPE rita_authentification_active gauge',
        f'rita_authentification_active {int(bool(AUTH_ENABLED))}',
        '# HELP rita_journalisation_acces_active Journalisation des accès activée (1) ou non (0).',
        '# TYPE rita_journalisation_acces_active gauge',
        f'rita_journalisation_acces_active {int(bool(LOG_ACCESS_ENABLED))}',
        '# HELP rita_limite_debit_par_minute Limite de débit configurée, par minute (0 = désactivée).',
        '# TYPE rita_limite_debit_par_minute gauge',
        f'rita_limite_debit_par_minute{{portee="ip"}} {RATE_LIMIT}',
        f'rita_limite_debit_par_minute{{portee="cle"}} {RATE_LIMIT_CLE}',
        '# HELP rita_limites_atteintes_total Requêtes refusées en 429, par type de quota.',
        '# TYPE rita_limites_atteintes_total counter',
        f'rita_limites_atteintes_total{{identite="ip"}} {get_rejets()["ip"]}',
        f'rita_limites_atteintes_total{{identite="cle"}} {get_rejets()["cle"]}',
    ]
    return '\n'.join(lignes) + '\n'


def reponse_metrics() -> PlainTextResponse:
    """Réponse `/metrics` prête à être scrapée par Prometheus."""
    return PlainTextResponse(
        rendre_prometheus(),
        media_type='text/plain; version=0.0.4; charset=utf-8',
    )


def metrics_actives() -> bool:
    """`RITA_METRICS=0` désactive l'exposition (le comptage reste inoffensif)."""
    return os.getenv('RITA_METRICS', '1').lower() not in ('0', 'false', 'non', 'no')
