"""Tests des métriques d'exploitation (§9.1) — exposition Prometheus.

Vérifie le comptage (méthode, chemin de route, statut), la durée, la cardinalité
bornée (une URL inconnue ne crée pas de série) et le fait que les réponses
produites par les autres middlewares (429, 401) sont bien comptées — c'est la
raison pour laquelle le middleware de métriques est branché en premier.
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.security import auth_middleware, rate_limit
from server.security.auth_middleware import AuthMiddleware
from server.security.metrics import MetricsMiddleware, rendre_prometheus, reinitialiser
from server.security.rate_limit import RateLimitMiddleware


@pytest.fixture(autouse=True)
def _etat_neuf():
    """Compteurs et quota de débit remis à zéro entre deux tests."""
    reinitialiser()
    rate_limit._requests.clear()
    yield
    reinitialiser()
    rate_limit._requests.clear()


def _client(*middlewares) -> TestClient:
    """Petite app avec les middlewares fournis (le premier est le plus externe)."""
    app = FastAPI()

    @app.get('/ping')
    def ping():
        return {'ok': True}

    for middleware in reversed(middlewares):
        app.middleware('http')(middleware)
    return TestClient(app)


def test_compte_les_requetes_et_la_duree():
    client = _client(MetricsMiddleware())
    assert client.get('/ping').status_code == 200
    assert client.get('/ping').status_code == 200

    texte = rendre_prometheus()
    assert '# TYPE rita_requetes_total counter' in texte
    assert 'rita_requetes_total{method="GET",path="/ping",status="200"} 2' in texte
    assert 'rita_duree_requete_secondes_count{path="/ping"} 2' in texte
    assert 'rita_duree_requete_secondes_sum{path="/ping"}' in texte
    assert 'rita_uptime_secondes' in texte


def test_cardinalite_bornee_par_le_chemin_de_route():
    """Une URL arbitraire tombe dans « autre » : pas de série par URL inventée."""
    client = _client(MetricsMiddleware())
    assert client.get('/route-inconnue/abc').status_code == 404
    assert client.get('/route-inconnue/xyz').status_code == 404

    texte = rendre_prometheus()
    assert 'rita_requetes_total{method="GET",path="autre",status="404"} 2' in texte
    assert 'route-inconnue' not in texte


def test_compte_les_rejets_de_limitation_de_debit(monkeypatch):
    """Le 429 est produit par un autre middleware : il doit apparaître."""
    monkeypatch.setattr(rate_limit, 'RATE_LIMIT', 1)
    client = _client(MetricsMiddleware(), RateLimitMiddleware())

    assert client.get('/ping').status_code == 200
    assert client.get('/ping').status_code == 429

    texte = rendre_prometheus()
    assert 'rita_requetes_total{method="GET",path="/ping",status="429"} 1' in texte


def test_compte_les_echecs_dauthentification(monkeypatch):
    monkeypatch.setattr(auth_middleware, 'AUTH_ENABLED', True)
    monkeypatch.setattr(auth_middleware, 'EXPECTED_API_KEY', 'clef-de-test')
    client = _client(MetricsMiddleware(), AuthMiddleware())

    assert client.get('/ping').status_code == 401
    assert client.get('/ping', headers={'X-API-Key': 'clef-de-test'}).status_code == 200

    texte = rendre_prometheus()
    assert 'rita_requetes_total{method="GET",path="/ping",status="401"} 1' in texte
    assert 'rita_requetes_total{method="GET",path="/ping",status="200"} 1' in texte


def test_posture_de_securite_exposee():
    """Les gauges d'exploitation permettent d'alerter sur une instance ouverte."""
    texte = rendre_prometheus()
    assert 'rita_authentification_active' in texte
    assert 'rita_journalisation_acces_active' in texte
    assert 'rita_limite_debit_par_minute' in texte
    plafonds = {ligne.split('{portee="')[1].split('"')[0]: int(ligne.split()[-1])
                for ligne in texte.splitlines()
                if ligne.startswith('rita_limite_debit_par_minute{')}
    assert set(plafonds) == {'ip', 'cle'}
    assert all(valeur > 0 for valeur in plafonds.values())


def test_scrape_prometheus_accepte_la_cle_en_parametre(monkeypatch):
    """Prometheus ne sait pas envoyer d'en-tête en scrape : la clé passe en
    paramètre (`?api_key=...`), que l'authentification doit accepter — c'est ce
    que documente deploy/observabilite/prometheus.yml."""
    monkeypatch.setattr(auth_middleware, 'AUTH_ENABLED', True)
    monkeypatch.setattr(auth_middleware, 'EXPECTED_API_KEY', 'clef-de-scrape')
    client = _client(AuthMiddleware())

    assert client.get('/ping', params={'api_key': 'clef-de-scrape'}).status_code == 200
    assert client.get('/ping', params={'api_key': 'fausse'}).status_code == 403
    assert client.get('/ping').status_code == 401
