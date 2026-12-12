"""Garde-fou de profondeur du classement (V3.10.12).

Un code à 8 ou 10 chiffres n'est défendable que si le critère qui sépare sa
fraction terminale de sa position est ATTESTÉ par les preuves de l'analyse. Or
la nomenclature termine souvent ses fractions par une clause que la photo ne
porte pas :

* origine  — 8712 00 30 10 « du Sri Lanka ou de la Tunisie » ;
* destination — 8518 22 00 10 « destinés à des aéronefs civils » ;
* procédé — 4202 11 10 10 « faits à la main » ;
* matière — 9403 60 90 « autres meubles en bois ».

Proposer un tel code revient à trancher un critère inconnu, ce que le cahier
des charges interdit (§11 : ne pas inventer ; §29 : la décision reste à
l'utilisateur). On remonte alors à la POSITION (4 chiffres), et les
subdivisions rencontrées restent visibles sous « subdivisions », avec le
critère à trancher.

La base ne contient pas tous les ancêtres (pas d'entrée pour 9506 11 00), donc
la hiérarchie ne se reconstruit pas par les codes : on compare la désignation
du code à son champ `position`, qui est le libellé HS4 de référence.
"""
from __future__ import annotations

import re

from server.tariff.search import _index, _vocabulaire

# Motifs de clause discriminante. Chacun capture le fragment qui doit être
# attesté : s'il l'est, la clause est justifiée et le code reste tel quel.
_PAYS = {
    'sri lanka', 'tunisie', 'chine', 'inde', 'pakistan', 'philippines', 'indonesie',
    'malaisie', 'thailande', 'vietnam', 'turquie', 'coree', 'japon', 'bresil',
    'russie', 'ukraine', 'etats-unis', 'suisse', 'norvege', 'cambodge', 'bangladesh',
    'birmanie', 'myanmar', 'taiwan', 'maroc', 'egypte', 'afrique', 'mexique',
    'canada', 'australie', 'serbie', 'bosnie', 'macedoine', 'moldavie', 'belarus',
    'kazakhstan', 'iran', 'arabie', 'emirats', 'israel', 'jordanie', 'singapour',
    'laos', 'nepal', 'bolivie', 'argentine', 'chili', 'perou', 'colombie', 'equateur',
}

_MOTIFS: tuple[tuple[str, re.Pattern], ...] = (
    ('origine', re.compile(
        r'\b(?:du|de la|de l\'|des|de|en provenance d[eu]\'?|originaires? d[eu]\'?)\s+'
        r'([A-Za-zÀ-ÿ\'\- ]{3,40})', re.IGNORECASE)),
    ('destination', re.compile(r'\bdestin[ée]s?\s+(?:à|aux?)\b([^,;]{3,60})', re.IGNORECASE)),
    ('procédé', re.compile(r'\b(faits? à la main|à la main|usin[ée]s?|obtenus? par [^,;]{3,40})',
                           re.IGNORECASE)),
    ('matière', re.compile(
        r'\ben\s+(?:matières?\s+)?(plastiques?|cuir|bois|caoutchouc|acier|verre|céramique|'
        r'textiles?|carton|papier|métal|aluminium|fonte|fibre)', re.IGNORECASE)),
)


def _mots(texte: str) -> set[str]:
    return set(_vocabulaire(texte or ''))


def _fraction(designation: str, position: str) -> str:
    """Partie de la désignation propre au code, au-delà de la position HS4."""
    designation = str(designation or '')
    position = str(position or '')
    if position and designation.startswith(position):
        return designation[len(position):].lstrip(' ,;')
    return ''


def _clause_non_attestee(fraction: str, preuves: set[str]) -> tuple[str, str] | None:
    """Retourne (critère, fragment) de la première clause non attestée."""
    if not fraction:
        return None
    for critere, motif in _MOTIFS:
        for m in motif.finditer(fraction):
            fragment = m.group(0)
            if critere == 'origine':
                # Un nom de pays n'est un critère d'origine que s'il en est un.
                pays = m.group(1).strip().lower()
                if not any(p in pays for p in _PAYS):
                    continue
            mots = _mots(fragment)
            if not mots:
                continue
            if mots & preuves:
                continue  # fragment repris par les preuves : critère attesté
            return critere, fragment.strip()
    return None


def _niveau_repli(code10: str, par_code10: dict) -> tuple[str, str, int] | None:
    """Niveau auquel ramener un code non défendable.

    Le générique de la sous-position (« 7010 10 00 », « 8205 20 00 » : le code
    CN8 qui se termine par 00) d'abord : c'est le niveau international stable.
    Sinon la position HS4. `None` si le code EST déjà ce générique — il n'y a
    alors rien de plus fin à lui reprocher.
    """
    generique = par_code10.get(code10[:6].ljust(10, '0'))
    if generique is not None:
        if generique['code10'] == code10:
            return None
        return generique['code'], generique['designation'], 8
    entree = par_code10.get(code10) or {}
    position = entree.get('position')
    if not position:
        return None
    return code10[:4], position, 4


def plafonner(candidats: list[dict], preuves_texte: list[str],
              source: str = '') -> tuple[list[dict], list[dict]]:
    """Ramène chaque candidat au niveau que les preuves justifient.

    Deux causes de repli : une clause discriminante non attestée (origine,
    destination, procédé, matière), ou aucune attestation du tout dans la
    fraction — le code ne repose alors sur rien d'observé.

    Exception : les candidats issus des NOTES EXPLICATIVES. La note officielle
    cite elle-même les codes (« les chaudières électriques ... 8516 10 11 ») :
    le critère n'est pas à déduire de la photo, il est écrit dans le texte.

    Retourne (candidats, questions). Les candidats repliés portent
    `niveau_justifie` et `subdivisions` ; une question par critère à trancher.
    """
    if not candidats or source == 'notes_explicatives':
        return candidats, []
    codes, _, _ = _index()
    par_code10 = {c['code10']: c for c in codes}
    preuves = _mots(' '.join(str(t) for t in preuves_texte if t))

    # 1. Niveau de repli de chaque candidat et cause éventuelle.
    prepares = []
    for cand in candidats:
        code10 = str(cand.get('code10') or '')
        entree = par_code10.get(code10) or {}
        position = entree.get('position') or ''
        fraction = _fraction(entree.get('designation') or cand.get('designation'), position)
        cible = _niveau_repli(code10, par_code10) if len(code10) > 4 and fraction else None
        if cible is None:
            prepares.append((cand, None, None, fraction))
            continue
        clause = _clause_non_attestee(fraction, preuves)
        if clause is None and not (_mots(fraction) & preuves):
            # Aucun mot de la fraction n'est repris par les preuves : rien
            # n'appuie ce code plutôt que son niveau supérieur.
            clause = ('désignation', fraction[:70])
        prepares.append((cand, clause, cible, fraction))

    # 2. Niveaux repliés : ils absorbent tous leurs frères en subdivisions.
    niveaux_replies = {cible[0] for _, clause, cible, _ in prepares if clause and cible}
    causes: dict[str, tuple] = {}
    for cand, clause, cible, fraction in prepares:
        if clause and cible:
            causes.setdefault(cible[0], clause)

    sortie: list[dict] = []
    par_niveau: dict[str, dict] = {}
    questions: list[dict] = []
    for cand, clause, cible, fraction in prepares:
        if not (clause and cible and cible[0] in niveaux_replies):
            cand.setdefault('niveau_justifie', len(re.sub(r'\D', '', str(cand.get('code') or ''))))
            cand.setdefault('longueur_fraction', len(fraction))
            sortie.append(cand)
            continue
        code_repli, designation_repli, niveau = cible
        critere, fragment = causes[code_repli]
        replie = par_niveau.get(code_repli)
        if replie is None:
            replie = {
                **cand,
                'code': code_repli,
                'designation': designation_repli,
                'niveau_justifie': niveau,
                'longueur_fraction': 0,
                'subdivisions': [],
                'raisons': list(cand.get('raisons') or []) + [
                    f'critère « {critere} » non attesté par les preuves '
                    f'(« {fragment} ») : proposition ramenée au niveau {niveau}'],
            }
            par_niveau[code_repli] = replie
            sortie.append(replie)
            questions.append({
                'champ': critere,
                'question': f"Le code {code_repli} se subdivise selon un critère de "
                            f"« {critere} » (« {fragment} ») que l'analyse ne permet pas "
                            "d'établir ; quelle est sa valeur ?",
                'impact': f'choix entre les subdivisions de {code_repli}',
            })
        replie.setdefault('subdivisions', []).append({
            'code': cand.get('code'),
            'code10': str(cand.get('code10') or ''),
            'critere': critere,
            'clause': fragment,
            'designation': cand.get('designation'),
        })
    # 3. À confiance égale, la fraction la plus courte désigne le code le plus
    # ciblé (« Claviers » 8471 60 avant « un clavier et un écran » 8471 30).
    sortie.sort(key=lambda c: (-float(c.get('confiance') or 0),
                               int(c.get('longueur_fraction') or 0),
                               str(c.get('code') or '')))
    return sortie, questions
