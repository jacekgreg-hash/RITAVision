"""Fixtures partagées par les tests du dépôt.

`moteur_designation_sur_base` isole les tests qui tournent sur une base
temporaire de quelques codes : ils vérifient la validité datée, le contrat JSON
et le format des preuves, pas la qualité du classement. Le scoring du moteur a
ses propres tests (`tests/test_search.py`) et son banc de bout en bout
(`sources_tarifaires/tests/test_classement_banc.py`), qui utilisent le vrai
moteur.
"""
import pytest


@pytest.fixture()
def moteur_designation_sur_base(monkeypatch):
    """Le moteur par désignation propose les codes déjà présents dans la base."""
    from sources_tarifaires import service
    from sources_tarifaires.db import get_session
    from sources_tarifaires.models import Nomenclature

    def faux(textes, limite=5):
        session = get_session()
        try:
            codes = [code for (code,) in session.query(Nomenclature.code)
                     .order_by(Nomenclature.code).limit(limite)]
        finally:
            session.close()
        return {
            'statut': 'candidats', 'source': 'designation',
            'candidats': [{'code': code, 'confiance': .6, 'raisons': ['base de test']}
                          for code in codes],
        }

    monkeypatch.setattr(service, 'rechercher_designation', faux)
    return faux
