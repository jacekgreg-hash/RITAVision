"""Alimente la base sources_tarifaires depuis l'extraction TARIC locale.

`tools/import_taric.py` produit déjà dans data/tariff/ les données officielles
que consomment les moteurs : nomenclature FR déclarable, notes explicatives de
la CN (NENC), RTC/EBTI valides et mesures TARIC. Ce module les convertit au
schéma de la couche « sources tarifaires » (une ligne = une preuve datée, avec
son poids juridique) sans aucun accès réseau : l'import est rejouable hors
ligne et idempotent.

Trois écarts entre la source et le schéma cible, assumés et documentés :

* l'extraction déclarable ne contient pas les niveaux supérieurs : les
  positions (SH4) manquantes sont créées avec la désignation officielle
  fournie par le champ `position`, et `code_parent` pointe vers le plus proche
  ancêtre réellement présent — aucun niveau intermédiaire n'est inventé ;
* l'extraction ne date pas chaque code : `date_debut_application` reste NULL
  (applicable depuis toujours au sens de `validite.filtre_validite`) ;
* les mesures TARIC dépendent d'une origine géographique, absente du modèle :
  seules les mesures ERGA OMNES (tous pays tiers, géo 1011) de type 103
  « droit de pays tiers » sont importées — les autres origines seraient
  indissociables une fois la colonne géo perdue.
"""
from __future__ import annotations

import json
import re
import sqlite3
from bisect import bisect_left
from datetime import date
from pathlib import Path

from .models import AvisClassement, MesureTaric, Nomenclature, Source, TexteNormatif

# Niveau de déclaration -> libellé du modèle (colonne `niveau`).
NIVEAUX = {2: 'SH2', 4: 'SH4', 6: 'SH6', 8: 'NC8', 10: 'TARIC10'}

# Mesures TARIC importées : tous pays tiers (ERGA OMNES), droit de pays tiers.
MESURE_GEO = '1011'
MESURE_TYPE = '103'

# Un code de note explicative : « 0102 29 10 » ou « 0101 » (position).
_CODE = re.compile(r'\d{4}(?:\s\d{2}){0,2}')


def _date_fr(v) -> date | None:
    """« 20/11/2023 », « 01-11-2018 », « 31.10.2019 » ou ISO -> date."""
    t = str(v or '').strip()
    if not t:
        return None
    m = re.fullmatch(r'(\d{2})[/.-](\d{2})[/.-](\d{4})', t)
    if m:
        j, mo, a = (int(x) for x in m.groups())
        try:
            return date(a, mo, j)
        except ValueError:
            return None
    try:
        return date.fromisoformat(t[:10])
    except ValueError:
        return None


def _chiffres(code: str) -> str:
    return ''.join(c for c in str(code or '') if c.isdigit())


def _code_lisible(chiffres: str) -> str:
    """« 6403510000 » -> « 6403 51 00 00 » (forme de la nomenclature FR)."""
    return ' '.join([chiffres[:4]] + [chiffres[i:i + 2] for i in range(4, len(chiffres) - 1, 2)])


def _cle_hierarchie(chiffres: str) -> str:
    """Chiffres significatifs d'un code : les paires finales à zéro sont le
    remplissage de la forme, pas un niveau — « 3207 00 00 » -> « 3207 »,
    « 6403 51 00 » -> « 6403 51 » (même convention que le champ `niveau`)."""
    while len(chiffres) > 2 and chiffres.endswith('00'):
        chiffres = chiffres[:-2]
    return chiffres


class _Index:
    """Index chiffres -> code de nomenclature, avec résolution par cascade."""

    def __init__(self, codes: dict[str, str]):
        self.codes = codes                      # chiffres -> code ('6403 51 00')
        self.tries = sorted(codes)

    def exact(self, chiffres: str) -> str | None:
        return self.codes.get(chiffres)

    def cascade(self, chiffres: str, minimum: int = 6) -> str | None:
        """Code le plus spécifique existant, du plus long au plus court.

        Un RTC ou une mesure déclaré au niveau TARIC10 porte aussi sur son
        niveau CN8 (principe de cascade TARIC, cf. server/tariff/fiscal.py).
        """
        for fin in (10, 8, 6):
            if fin > len(chiffres) or fin < minimum:
                continue
            trouve = self.codes.get(chiffres[:fin])
            if trouve:
                return trouve
        return None

    def intervalle(self, debut: str, fin: str) -> list[str]:
        """Codes dont les chiffres sont compris entre `debut` et `fin` inclus."""
        if debut > fin:
            debut, fin = fin, debut
        i = bisect_left(self.tries, debut)
        out = []
        while i < len(self.tries) and self.tries[i] <= fin:
            out.append(self.codes[self.tries[i]])
            i += 1
        return out

    def prefixe(self, chiffres: str) -> list[str]:
        """Codes couverts par un préfixe (note de position ou de sous-position).

        Une note portant sur la position 0101 vaut pour la position elle-même
        et pour toutes ses sous-positions : la liaison suit la couverture.
        """
        i = bisect_left(self.tries, chiffres)
        out = []
        while i < len(self.tries) and self.tries[i].startswith(chiffres):
            out.append(self.codes[self.tries[i]])
            i += 1
        return out


def _index_nomenclature(session) -> _Index:
    return _Index({_chiffres(c): c for c in
                   (r[0] for r in session.query(Nomenclature.code))})


# --- Nomenclature -------------------------------------------------------------

def importer_nomenclature(session, fichier: str | Path) -> dict:
    """Charge la nomenclature déclarable FR (codes, libellés, hiérarchie)."""
    doc = json.loads(Path(fichier).read_text(encoding='utf-8'))
    lignes = doc['codes'] if isinstance(doc, dict) else doc
    existants = set()
    positions: dict[str, str] = {}
    crees = 0
    for row in lignes:
        code = str(row['code']).strip()
        existants.add(code)
        niveau = NIVEAUX.get(int(row.get('niveau') or 0), 'TARIC10')
        valeurs = {
            'libelle': (row.get('designation') or '').strip(),
            'niveau': niveau,
            'date_debut_application': None,
            'date_fin_application': None,
        }
        designation = (row.get('position') or '').strip()
        if designation:
            positions.setdefault(_chiffres(code)[:4], designation)
        courant = session.get(Nomenclature, code)
        if courant is None:
            session.add(Nomenclature(code=code, **valeurs))
            crees += 1
        else:
            for k, v in valeurs.items():
                setattr(courant, k, v)
    session.flush()

    # Positions (SH4) absentes de l'extraction déclarable : leur désignation
    # officielle est fournie pour chaque code (`position`), on la réutilise
    # telle quelle plutôt que d'inventer un libellé. Si une position est déjà
    # déclarable sous une autre forme (« 4417 00 00 »), on ne la duplique pas.
    positions_crees = 0
    cles = {_cle_hierarchie(_chiffres(code)) for code in existants}
    for chiffres, libelle in positions.items():
        # Même forme que les codes de l'extraction : « 3207 » s'écrit
        # « 3207 00 00 » (niveau 4, paires non significatives à zéro).
        if chiffres in cles:
            continue
        code_position = _code_lisible(chiffres + '0' * (8 - len(chiffres)))
        if code_position in existants or session.get(Nomenclature, code_position) is not None:
            continue
        session.add(Nomenclature(code=code_position, libelle=libelle, niveau='SH4',
                                 date_debut_application=None, date_fin_application=None))
        positions_crees += 1
    session.flush()

    # Hiérarchie : plus proche ancêtre réellement présent ('0102 29 10 10' ->
    # '0102 29 10' -> '0102 29' -> '0102'). Les niveaux intermédiaires absents
    # de l'extraction sont sautés, jamais fabriqués.
    par_cle = {_cle_hierarchie(_chiffres(code)): code
               for (code,) in session.query(Nomenclature.code)}
    parents = 0
    for (code,) in session.query(Nomenclature.code):
        cle = _cle_hierarchie(_chiffres(code))
        parent = None
        for fin in range(len(cle) - 2, 1, -2):
            if cle[:fin] in par_cle:
                parent = par_cle[cle[:fin]]
                break
        ligne = session.get(Nomenclature, code)
        if ligne.code_parent != parent:
            ligne.code_parent = parent
            parents += bool(parent)
    session.commit()
    return {'nomenclatures': crees, 'positions': positions_crees, 'parents': parents}


# --- Notes explicatives de la CN (NENC) --------------------------------------

def _codes_note(codes: str) -> list[tuple[str, str | None]]:
    """Décompose le champ `codes` d'une note en (début, fin|None) en chiffres.

    Gère les plages « 0102 21 10 à 0102 29 99 » et les listes
    « 0101 29 10 et 0101 29 90 ».
    """
    texte = str(codes or '')
    out: list[tuple[str, str | None]] = []
    plages = []
    for m in re.finditer(r'(\d{4}(?:\s\d{2}){0,2})\s*à\s*(\d{4}(?:\s\d{2}){0,2})', texte):
        plages.append(m.span())
        out.append((_chiffres(m.group(1)), _chiffres(m.group(2))))
    reste = list(texte)
    for debut, fin in plages:
        for i in range(debut, fin):
            reste[i] = ' '
    for m in _CODE.finditer(''.join(reste)):
        out.append((_chiffres(m.group(0)), None))
    return out


def importer_notes(session, fichier: str | Path) -> dict:
    """Charge les notes explicatives de la CN comme textes normatifs EUR-Lex."""
    doc = json.loads(Path(fichier).read_text(encoding='utf-8'))
    source = session.query(Source).filter_by(nom='EUR-Lex').one_or_none()
    if source is None:
        raise RuntimeError("Source 'EUR-Lex' absente — lancer d'abord `init-sources`.")

    reference = ''
    source_notes = doc.get('reference') or ''
    m = re.search(r'\b(\d{5}[A-Z]{2}\d{4}\(\d+\))', source_notes)
    if m:
        reference = f'NENC {m.group(1)}'
    # Le texte consolidé est daté dans sa référence (« FR — 31.10.2019 ») :
    # les notes s'appliquent à partir de cette publication.
    m_date = re.search(r'(\d{2}\.\d{2}\.\d{4})', source_notes)
    debut = _date_fr(m_date.group(1)) if m_date else None
    reference = reference or 'NENC'

    index = _index_nomenclature(session)
    connus = {(t.type, t.reference_officielle, t.contenu): t
              for t in session.query(TexteNormatif).all()}

    crees = liens = non_lies = 0
    for segment in doc.get('segments') or []:
        contenu = (segment.get('texte') or '').strip()
        if not contenu:
            continue
        codes: list[str] = []
        for debut_code, fin_code in _codes_note(segment.get('codes')):
            trouves = index.intervalle(debut_code, fin_code) if fin_code else index.prefixe(debut_code)
            codes.extend(c for c in trouves if c not in codes)
        if not codes:
            non_lies += 1
            continue
        texte = connus.get(('note explicative', reference, contenu))
        if texte is None:
            texte = TexteNormatif(
                type='note explicative', contenu=contenu, reference_officielle=reference,
                source_id=source.id, date_debut_application=debut,
            )
            session.add(texte)
            connus[('note explicative', reference, contenu)] = texte
            crees += 1
        for code in codes:
            nomenclature = session.get(Nomenclature, code)
            if nomenclature is not None and nomenclature not in texte.nomenclatures:
                texte.nomenclatures.append(nomenclature)
                liens += 1
    session.commit()
    return {'textes': crees, 'liens': liens, 'notes_non_liees': non_lies}


# --- Renseignements tarifaires contraignants (RTC/EBTI) ----------------------

def importer_rti(session, fichier: str | Path, aujourdhui: date | None = None) -> dict:
    """Charge les RTC valides (data/tariff/ebti.sqlite) comme avis de classement."""
    source = session.query(Source).filter_by(nom='EBTI').one_or_none()
    if source is None:
        raise RuntimeError("Source 'EBTI' absente — lancer d'abord `init-sources`.")
    jour = aujourdhui or date.today()
    index = _index_nomenclature(session)
    connus = {(a.type, a.numero): a for a in session.query(AvisClassement).all()}

    crees = sans_code = 0
    con = sqlite3.connect(f'file:{Path(fichier)}?mode=ro', uri=True)
    try:
        lignes = con.execute('SELECT ref, debut, fin, mask10, description FROM rti').fetchall()
    finally:
        con.close()
    for ref, debut_brut, fin_brut, mask, description in lignes:
        numero = str(ref or '').strip()
        if not numero:
            continue
        emission = _date_fr(debut_brut)
        expiration = _date_fr(fin_brut)
        # Le masque ne contient que les positions certaines : on s'arrête au
        # premier joker, puis on rattache le code le plus spécifique existant.
        prefixe = _chiffres(str(mask or '').split('*')[0])
        code = index.cascade(prefixe) if prefixe else None
        sans_code += code is None
        valeurs = {
            'description_produit': (description or '').strip(),
            'code_nomenclature': code,
            'justification': None,
            'date_emission': emission,
            'date_expiration': expiration,
            'est_actif': bool(expiration is None or expiration >= jour),
            'en_cache': False,
            'source_id': source.id,
        }
        courant = connus.get(('BTI', numero))
        if courant is None:
            courant = AvisClassement(type='BTI', numero=numero, **valeurs)
            session.add(courant)
            connus[('BTI', numero)] = courant
            crees += 1
        else:
            for k, v in valeurs.items():
                setattr(courant, k, v)
    session.commit()
    return {'avis': crees, 'sans_code': sans_code}


# --- Mesures TARIC ------------------------------------------------------------

def importer_mesures(session, fichier: str | Path,
                     geo: str = MESURE_GEO, type_mesure: str = MESURE_TYPE) -> dict:
    """Charge le droit de pays tiers (ERGA OMNES) par code de nomenclature."""
    index = _index_nomenclature(session)
    connus = {(m.code_nomenclature, m.type_mesure, m.date_debut): m
              for m in session.query(MesureTaric).all()}

    con = sqlite3.connect(f'file:{Path(fichier)}?mode=ro', uri=True)
    try:
        lignes = con.execute(
            'SELECT code10, type_nom, taux, debut, fin FROM mesures WHERE geo=? AND type=?',
            (geo, type_mesure),
        ).fetchall()
    finally:
        con.close()

    par_cle: dict[tuple[str, date | None], list[tuple[int, float | None, date | None]]] = {}
    sans_code = 0
    for code10, _type_nom, taux, debut, fin in lignes:
        code = index.cascade(_chiffres(code10))
        if code is None:
            sans_code += 1
            continue
        cle = (code, _date_fr(debut))
        # Spécificité = profondeur du code retrouvé : une mesure déclarée au
        # TARIC10 l'emporte sur la même mesure héritée du niveau CN8.
        par_cle.setdefault(cle, []).append(
            (len(_chiffres(code)), float(taux) if taux is not None else None, _date_fr(fin))
        )

    crees = ambigus = 0
    for (code, date_debut), candidats in par_cle.items():
        specifique = max(c[0] for c in candidats)
        retenus = [c for c in candidats if c[0] == specifique]
        taux = {c[1] for c in retenus if c[1] is not None}
        if len(taux) > 1:
            # Deux mesures officielles se contredisent au même niveau : on
            # n'en choisit aucune (aucune donnée n'est inventée ni arbitrée).
            ambigus += 1
            continue
        fins = [c[2] for c in retenus]
        valeurs = {'taux': next(iter(taux), None),
                   'date_fin': None if any(f is None for f in fins) else max(fins)}
        courant = connus.get((code, type_mesure, date_debut))
        if courant is None:
            session.add(MesureTaric(code_nomenclature=code, type_mesure=type_mesure,
                                    date_debut=date_debut, **valeurs))
            crees += 1
        else:
            for k, v in valeurs.items():
                setattr(courant, k, v)
    session.commit()
    return {'mesures': crees, 'sans_code': sans_code, 'contradictoires': ambigus}


# --- Orchestration ------------------------------------------------------------

def importer_depuis_tarif(session, dossier: str | Path = 'data/tariff') -> dict:
    """Convertit toute l'extraction TARIC locale en preuves tarifaires datées."""
    base = Path(dossier)
    resultat = {
        'nomenclature': importer_nomenclature(session, base / 'nomenclature_fr.json'),
        'notes': importer_notes(session, base / 'notes_cn_fr.json'),
        'rti': importer_rti(session, base / 'ebti.sqlite'),
        'mesures': importer_mesures(session, base / 'fiscal.sqlite'),
    }
    return resultat
