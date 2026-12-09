#!/usr/bin/env python
"""Banc d'ambiguïtés sémantiques — mesure le classement sur des objets dont le
nom seul ne suffit pas (matière/usage indispensables).

Usage : venv/Scripts/python.exe tools/banc_ambiguites.py
Chaque cas : légende réaliste (sans marque, objet=None -> chemin le plus dur)
et le préfixe HS attendu. Sortie : OK/KO par cas + synthèse, comme le banc §26.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from server.tariff.engine import propose_classement  # noqa: E402

CAS = [
    ('bouteille plastique', 'bouteille en plastique transparent avec bouchon vissable', '3923'),
    ('bouteille en verre', 'bouteille en verre vert pour vin, avec bouchon liège', '7010'),
    ('souris ordinateur', 'souris sans fil pour ordinateur, connexion bluetooth', '8471'),
    ('poêle à frire', 'poêle à frire antiadhésive pour cuisiner les œufs', '7323'),
    ('lunettes de vue', 'lunettes de vue correctrices avec monture plastique noire', '9004'),
    ('lunettes de soleil', 'lunettes de soleil avec verres teintés noires', '9003'),
    ('montre connectée', 'montre connectée smartwatch écran tactile bracelet silicone', '9102'),
    ('ampoule LED', 'ampoule LED vissable culot E27 pour lampe de salon', '8539'),
    ('câble USB', 'câble USB-C pour recharger un téléphone', '8544'),
    ('brosse à dents', 'brosse à dents manuelle pour se brosser les dents', '9608'),
    ('serviette de toilette', 'serviette de toilette en éponge de coton pour se sécher', '6302'),
    ('vase', 'vase en verre pour mettre des fleurs', '7013'),
]


def main() -> int:
    ok = 0
    for objet, caption, attendu in CAS:
        r = propose_classement({'objet': None, 'marque': None}, caption, [])
        top = r['candidats'][0]['code'].replace(' ', '') if r['candidats'] else 'RIEN'
        good = top.startswith(attendu)
        ok += good
        print(('OK ' if good else 'KO ') + f'{objet:22s} -> {top[:6]:8s} attendu {attendu}'
              + ('' if good else f'  [{r["statut"]}]'))
    print(f'\nSynthèse ambiguïtés : {ok}/{len(CAS)} exacts en top-1')
    return 0


if __name__ == '__main__':
    sys.exit(main())
