"""Tests de la route /api/v1/analysis — branchement V3.10 (§4).

`test_fusion_sources.py` couvre le service et `fuse()`, mais pas le câblage
propre à la route : date d'opération reçue en Form, repli sur `objet` puis sur
les premiers mots de la légende, et échec du service qui ne bloque JAMAIS
l'analyse. Ces trois points sont vérifiés ici avec une vision/OCR factices,
pour ne pas dépendre de la variance du LLM.
"""
from datetime import date
from io import BytesIO

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from server.api import routes
from sources_tarifaires import import_sources
from sources_tarifaires.db import get_session, init_db, reset_engine
from sources_tarifaires.models import AvisClassement, Nomenclature, Source

# Base temporaire à un seul code : le moteur par désignation est remplacé
# (fixture de conftest.py) — la route est testée sur son câblage.
pytestmark = pytest.mark.usefixtures('moteur_designation_sur_base')


VISION_FAST = {
    'caption': 'Un marteau en acier à manche en bois, marqué WEDO.',
    'objet': 'marteau',
    'marque': None,
    'caracteristiques': ['manche en bois'],
    'couleurs': ['gris'],
    'texte_visible': ['WEDO'],
    'identification_confiance': .8,
}


@pytest.fixture()
def base_tarif(tmp_path, monkeypatch):
    """Base des sources tarifaires : nomenclature EUR-Lex + avis EBTI valides."""
    monkeypatch.setenv('RITA_SOURCES_DB_PATH', str(tmp_path / 'route_tarif.sqlite'))
    reset_engine()
    init_db()
    s = get_session()
    import_sources.import_sources_defaut(s)
    s.add(Nomenclature(code='7323', libelle="Articles de ménage ou d'hygiène domestique en acier",
                       niveau='SH6', date_debut_application=date(2020, 1, 1),
                       date_fin_application=date(2027, 1, 1)))
    src_ebti = s.query(Source).filter_by(nom='EBTI').one()
    s.add(AvisClassement(
        type='BTI', numero='BTI-MARTEAU-1', description_produit='marteau en acier à manche',
        code_nomenclature='7323', est_actif=True, en_cache=True, source_id=src_ebti.id,
        date_emission=date(2023, 1, 1), date_expiration=date(2030, 1, 1),
    ))
    s.commit()
    yield s
    s.close()
    reset_engine()


@pytest.fixture()
def client(monkeypatch):
    """Route montée sur une app nue, moteurs d'IA remplacés par des sorties fixes."""
    image = Image.new('RGB', (32, 32), (200, 200, 200))
    monkeypatch.setattr(routes, 'analyze', lambda p: {
        'fast': dict(VISION_FAST), 'fast_time': 0.01, 'image': image,
        'caption_raw': VISION_FAST['caption'], 'meta': {},
    })
    monkeypatch.setattr(routes, 'ocr_detailed', lambda p: {
        'text': ['WEDO'], 'time': 0.01, 'meta': {},
    })
    # Pas de candidat local -> la route irait chercher le web : on l'en neutralise.
    monkeypatch.setattr(routes, 'search_candidates', lambda *a, **k: [])
    monkeypatch.setattr(routes, 'search_external', lambda *a, **k: {
        'statut': 'ignoree', 'candidats': [], 'queries': [],
        'meta': {'nb_images_evaluees': 0}, 'llm_extraction': {'statut': 'ignore'},
    })
    # La persistance ne doit pas écrire dans data/rita.sqlite pendant les tests.
    monkeypatch.setattr(routes.store, 'save_analysis', lambda *a, **k: 'test-id')

    app = FastAPI()
    app.include_router(routes.router)
    return TestClient(app)


def _image_bytes() -> bytes:
    buf = BytesIO()
    Image.new('RGB', (32, 32), (200, 200, 200)).save(buf, format='JPEG')
    return buf.getvalue()


def _post(client, date_operation: str | None):
    data = {'date_operation': date_operation} if date_operation else {}
    return client.post('/api/v1/analysis',
                       files={'image': ('photo.jpg', _image_bytes(), 'image/jpeg')},
                       data=data)


def test_route_expose_les_preuves_tarifaires_et_les_evidences(base_tarif, client):
    r = _post(client, '2024-06-01')
    assert r.status_code == 200
    body = r.json()

    # La preuve brute est exposée telle quelle, datée de l'opération demandée.
    assert body['preuves_tarifaires']['date_operation'] == '2024-06-01'
    assert [n['code'] for n in body['preuves_tarifaires']['nomenclatures']] == ['7323']
    assert [a['numero'] for a in body['preuves_tarifaires']['avis_classement']] == ['BTI-MARTEAU-1']

    # ... et arrive dans la fusion sous forme d'Evidence identifiables.
    tarifaires = [e for e in body['preuves'] if e['source'].startswith('sources_tarifaires:')]
    assert {e['source'] for e in tarifaires} == {'sources_tarifaires:EUR-Lex', 'sources_tarifaires:EBTI'}
    assert any(e['value'].startswith('BTI-MARTEAU-1') for e in tarifaires)
    # §29 : la preuve tarifaire reste un support, jamais une confirmation.
    assert all(e['role'] in ('support', 'faible') for e in tarifaires)


def test_route_date_par_defaut_et_date_hors_validite(base_tarif, client):
    # Sans date_operation : la route retombe sur la date du jour.
    body = _post(client, None).json()
    assert body['preuves_tarifaires']['date_operation'] == date.today().isoformat()

    # Au-delà de l'expiration (2030-01-01) : le filtre de validité exclut tout,
    # donc aucune preuve tarifaire ne rejoint la fusion.
    body = _post(client, '2031-06-01').json()
    assert body['preuves_tarifaires']['date_operation'] == '2031-06-01'
    assert body['preuves_tarifaires']['avis_classement'] == []
    assert not [e for e in body['preuves'] if e['source'].startswith('sources_tarifaires:')]


def test_route_repli_sur_la_legende_quand_objet_absent(base_tarif, monkeypatch, client):
    # Sans `objet` (ici enrich_vision neutralisé) : la route interroge les
    # sources avec les six premiers mots de la légende.
    monkeypatch.setattr(routes, 'enrich_vision', lambda *a, **k: None)
    monkeypatch.setattr(routes, 'analyze', lambda p: {
        'fast': dict(VISION_FAST, objet=None), 'fast_time': 0.01,
        'image': Image.new('RGB', (32, 32)), 'caption_raw': '', 'meta': {},
    })
    body = _post(client, '2024-06-01').json()
    assert body['preuves_tarifaires']['produit'] == 'Un marteau en acier à manche'
    assert [a['numero'] for a in body['preuves_tarifaires']['avis_classement']] == ['BTI-MARTEAU-1']


def test_route_survit_a_un_echec_des_sources(base_tarif, monkeypatch, client):
    """Une panne des sources tarifaires ne doit jamais bloquer l'analyse."""
    import sources_tarifaires.service as service

    def _boom(*a, **k):
        raise RuntimeError('base indisponible')

    monkeypatch.setattr(service, 'rechercher_preuves', _boom)
    r = _post(client, '2024-06-01')
    assert r.status_code == 200
    body = r.json()
    assert body['preuves_tarifaires']['statut'] == 'indisponible'
    assert 'base indisponible' in body['preuves_tarifaires']['raison']
    assert not [e for e in body['preuves'] if e['source'].startswith('sources_tarifaires:')]
