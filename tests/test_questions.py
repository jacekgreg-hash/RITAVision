"""Le moteur ne peut pas hésiter en silence (§9, §11, §31.3).

Mesuré sur le banc de 20 photos : quatre cas rendaient plusieurs positions avec
`questions` vide — l'utilisateur voyait des codes concurrents sans savoir quoi
regarder — et trois cas annonçaient « candidats à départager » avec un seul
candidat. Ces tests verrouillent les deux côtés de la règle :

* hésitation (second candidat au niveau du premier) → une question, toujours ;
* choix tranché par les preuves → statut `candidat_dominant`, sans question.
"""
import json
from pathlib import Path

import pytest

from server.tariff.engine import ECART_HESITATION, propose_classement

RAPPORT = Path('data/test_20images/rapport.json')


def test_hesitation_pose_toujours_une_question():
    # Clavier : « clavier seul » et « machine avec clavier et écran » sont au
    # même niveau de preuve — le moteur doit demander lequel.
    r = propose_classement({'objet': 'clavier'}, "un clavier d'ordinateur Logitech", [])
    assert len(r['candidats']) >= 2
    ecart = r['candidats'][0]['confiance'] - r['candidats'][1]['confiance']
    assert ecart <= ECART_HESITATION
    assert r['questions'], 'hésitation sans question'
    assert r['statut'] == 'candidats_a_departager'


def test_choix_tranche_ne_pose_pas_de_question():
    # Marteau : 8205 20 00 (marteaux et masses) domine nettement les autres
    # outils du même chapitre — inutile d'interroger l'utilisateur.
    r = propose_classement({'objet': 'marteau'}, 'un marteau à manche en bois', [])
    ecart = r['candidats'][0]['confiance'] - r['candidats'][1]['confiance']
    assert ecart > ECART_HESITATION
    assert r['statut'] == 'candidat_dominant'
    assert not r['questions']


def test_un_seul_candidat_n_est_pas_a_departager():
    r = propose_classement({'objet': 'raquette'}, 'une raquette de tennis Wilson', [])
    assert len(r['candidats']) == 1
    assert r['statut'] == 'candidat_dominant'
    assert not r['questions']


@pytest.mark.skipif(not RAPPORT.exists(), reason='rapport du banc de 20 images absent')
def test_invariant_sur_les_20_photos():
    """Aucune hésitation muette sur les preuves réelles."""
    with open(RAPPORT, encoding='latin-1') as f:
        lignes = json.load(f)['resultats']
    fautifs = []
    for r in lignes:
        res = propose_classement({'objet': r.get('objet'), 'marque': r.get('marque')},
                                 r.get('legende') or '', r.get('ocr') or [])
        cands = res['candidats']
        if len(cands) < 2:
            continue
        ecart = float(cands[0].get('confiance') or 0) - float(cands[1].get('confiance') or 0)
        if ecart <= ECART_HESITATION and not res['questions']:
            fautifs.append((r['image'], [c['code'] for c in cands[:3]]))
        if res['questions'] and res['statut'] != 'candidats_a_departager':
            fautifs.append((r['image'], 'question sans statut à départager'))
    assert not fautifs, f'hésitations muettes : {fautifs}'


@pytest.mark.skipif(not RAPPORT.exists(), reason='rapport du banc de 20 images absent')
def test_les_avis_sont_cites_mais_ne_tranchent_pas():
    """Les RTC éclairent la question, ils ne choisissent pas le code.

    Sur les preuves réelles du clavier, un avis couvre 8471 30 00 (« machine
    avec clavier et écran ») : s'il tranchait, le moteur proposerait la mauvaise
    position pour un clavier seul. Il est donc cité, et la question reste posée.
    """
    with open(RAPPORT, encoding='latin-1') as f:
        lignes = {r['image']: r for r in json.load(f)['resultats']}
    r = lignes['clavier']
    res = propose_classement({'objet': r.get('objet'), 'marque': r.get('marque')},
                             r.get('legende') or '', r.get('ocr') or [])
    assert res['statut'] == 'candidats_a_departager'
    question = res['questions'][0]['question']
    assert 'Avis de classement' in question
    assert '8471 30 00' in question
    # et le code dominant reste celui du clavier, pas celui de l'avis
    assert res['candidats'][0]['code'].startswith('8471 60')
