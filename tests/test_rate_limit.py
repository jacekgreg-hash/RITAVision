"""Tests de la limitation de débit par clé API (§9.1).

Le point sensible : le quota n'est accordé qu'à une clé **valide** et seulement
si l'authentification est active. Sinon un client obtiendrait un quota neuf à
chaque clé inventée — c'est exactement ce que vérifient les tests ci-dessous.
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.security import auth_middleware, rate_limit
from server.security.auth_middleware import AuthMiddleware
from server.security.metrics import rendre_prometheus, reinitialiser
from server.security.rate_limit import RateLimitMiddleware


@pytest.fixture(autouse=True)
def _etat_neuf():
    rate_limit.reinitialiser()
    reinitialiser()
    yield
    rate_limit.reinitialiser()


def _client(*middlewares) -> TestClient:
    """Petite app avec les middlewares fournis (le premier est le plus externe)."""
    app = FastAPI()

    @app.get('/ping')
    def ping():
        return {'ok': True}

    for middleware in reversed(middlewares):
        app.middleware('http')(middleware)
    return TestClient(app)


def _activer_auth(monkeypatch, cle: str = 'clef-de-test') -> str:
    """Active l'authentification pour le limiteur et pour le middleware d'auth."""
    monkeypatch.setattr(rate_limit, 'AUTH_ENABLED', True)
    monkeypatch.setattr(rate_limit, 'EXPECTED_API_KEY', cle)
    monkeypatch.setattr(auth_middleware, 'AUTH_ENABLED', True)
    monkeypatch.setattr(auth_middleware, 'EXPECTED_API_KEY', cle)
    return cle


# --- Quota par clé API --------------------------------------------------------

def test_quota_par_cle_validee(monkeypatch):
    cle = _activer_auth(monkeypatch)
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT_CLE', 2)
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT', 60)
    client = _client(RateLimitMiddleware(), AuthMiddleware())
    entetes = {'X-API-Key': cle}

    assert client.get('/ping', headers=entetes).status_code == 200
    assert client.get('/ping', headers=entetes).status_code == 200
    refus = client.get('/ping', headers=entetes)
    assert refus.status_code == 429
    assert refus.headers['X-RateLimit-Scope'] == 'cle'
    assert int(refus.headers['Retry-After']) > 0
    # Le quota IP n'a pas été consommé : une requête sans clé passe encore.
    assert client.get('/ping').status_code == 401


def test_deux_cles_valides_ont_des_quotas_distincts(monkeypatch):
    """Une clé valide = une identité ; la limite est par clé, pas globale."""
    monkeypatch.setattr(rate_limit, 'AUTH_ENABLED', True)
    monkeypatch.setattr(rate_limit, 'EXPECTED_API_KEY', 'clef-A')
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT_CLE', 1)
    client = _client(RateLimitMiddleware())

    assert client.get('/ping', headers={'X-API-Key': 'clef-A'}).status_code == 200
    assert client.get('/ping', headers={'X-API-Key': 'clef-A'}).status_code == 429
    # Autre clé valide (simulée) : quota indépendant.
    monkeypatch.setattr(rate_limit, 'EXPECTED_API_KEY', 'clef-B')
    assert client.get('/ping', headers={'X-API-Key': 'clef-B'}).status_code == 200


# --- Repli sur l'IP : pas de contournement ------------------------------------

def test_cle_invalide_partage_le_quota_ip(monkeypatch):
    """Changer de clé à chaque requête ne donne pas un quota neuf."""
    _activer_auth(monkeypatch)
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT', 2)
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT_CLE', 100)
    client = _client(RateLimitMiddleware(), AuthMiddleware())

    assert client.get('/ping', headers={'X-API-Key': 'fausse-1'}).status_code == 403
    assert client.get('/ping', headers={'X-API-Key': 'fausse-2'}).status_code == 403
    # Troisième requête, encore une autre clé inventée : quota IP épuisé.
    refus = client.get('/ping', headers={'X-API-Key': 'fausse-3'})
    assert refus.status_code == 429
    assert refus.headers['X-RateLimit-Scope'] == 'ip'


def test_authentification_desactivee_ignore_la_cle(monkeypatch):
    """Sans authentification active, une clé ne peut pas ouvrir un quota dédié."""
    monkeypatch.setattr(rate_limit, 'AUTH_ENABLED', False)
    monkeypatch.setattr(rate_limit, 'EXPECTED_API_KEY', 'clef-de-test')
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT', 2)
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT_CLE', 1000)
    client = _client(RateLimitMiddleware())

    assert client.get('/ping', headers={'X-API-Key': 'clef-de-test'}).status_code == 200
    assert client.get('/ping', headers={'X-API-Key': 'autre-cle'}).status_code == 200
    assert client.get('/ping', headers={'X-API-Key': 'encore-une'}).status_code == 429


# --- Comportements annexes ----------------------------------------------------

def test_plafond_zero_desactive_la_limitation(monkeypatch):
    """`RITA_RATE_LIMIT=0` doit désactiver, pas tout refuser (cf. .env.example)."""
    monkeypatch.setattr(rate_limit, 'AUTH_ENABLED', False)
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT', 0)
    client = _client(RateLimitMiddleware())

    for _ in range(5):
        assert client.get('/ping').status_code == 200


def test_entetes_de_quota(monkeypatch):
    monkeypatch.setattr(rate_limit, 'AUTH_ENABLED', False)
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT', 10)
    client = _client(RateLimitMiddleware())

    reponse = client.get('/ping')
    assert reponse.headers['X-RateLimit-Limit'] == '10'
    assert reponse.headers['X-RateLimit-Remaining'] == '9'
    assert reponse.headers['X-RateLimit-Scope'] == 'ip'
    assert int(reponse.headers['X-RateLimit-Reset']) > 0


def test_la_cle_nest_jamais_exposee(monkeypatch):
    """Ni en-tête, ni métrique : seule une empreinte vit en mémoire."""
    cle = _activer_auth(monkeypatch)
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT_CLE', 1)
    client = _client(RateLimitMiddleware())

    reponse = client.get('/ping', headers={'X-API-Key': cle})
    assert cle not in ' '.join(f'{k} {v}' for k, v in reponse.headers.items())
    refus = client.get('/ping', headers={'X-API-Key': cle})
    assert refus.status_code == 429
    assert cle not in rendre_prometheus()
    assert cle not in refus.text


def test_rejets_exposes_dans_les_metriques(monkeypatch):
    cle = _activer_auth(monkeypatch)
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT_CLE', 1)
    client = _client(RateLimitMiddleware())

    assert client.get('/ping', headers={'X-API-Key': cle}).status_code == 200
    assert client.get('/ping', headers={'X-API-Key': cle}).status_code == 429

    texte = rendre_prometheus()
    assert 'rita_limites_atteintes_total{identite="cle"} 1' in texte
    assert 'rita_limites_atteintes_total{identite="ip"} 0' in texte
    assert 'rita_limite_debit_par_minute{portee="cle"} 1' in texte
