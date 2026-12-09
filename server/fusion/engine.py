from server.evidence.engine import apply_evidence, clean_text, similarity
from server.models.schemas import AnalysisResponse, Evidence, ProductIdentification
from server.utils.normalize import normalize_model_output


def unique(values):
    result = []
    for value in values or []:
        value = str(value).strip()
        if value and value not in result:
            result.append(value)
    return result


def fuse(vision, ocr_text, timings, verification=None, preuves_tarifaires=None):
    """Fusionne les preuves en une identification unique.

    `preuves_tarifaires` (V3.10, optionnel) : sortie de preuves_pour_fusion()
    de sources_tarifaires — chaque preuve est pondérée par le poids juridique
    de sa source (TARIC/EUR-Lex contraignants, EBTI avis, web indicatif).
    """
    data = apply_evidence(normalize_model_output(vision), ocr_text)
    data['texte_visible'] = unique(data.get('texte_visible'))[:5]
    data['caracteristiques'] = unique(data.get('caracteristiques'))[:5]

    contradictions = []
    evidence = []
    # Corroboration vision+OCR : si le texte OCR contient la valeur vue par la
    # vision (marque ou objet), la confiance monte à 0,70 — mais reste un rôle
    # « support » : jamais « confirmé » sur la seule base de la vision (§8).
    ocr_blob = ' | '.join(str(t) for t in (ocr_text or [])).lower()

    def _corrobore(value) -> bool:
        v = str(value or '').strip().lower()
        return bool(v) and v in ocr_blob

    if data.get('marque'):
        conf = .70 if _corrobore(data['marque']) else min(float(data.get('identification_confiance', 0)), .30)
        # V3.9.9 (#7) : marque issue d'un OCR flou -> jamais un support fort,
        # même corroborée (le fuzzy peut inventer une marque plausible).
        if data.get('marque_source') == 'ocr_flou':
            conf = min(conf, .40)
        evidence.append(Evidence(source='vision', field='marque', value=data['marque'],
                                 confidence=conf, role='support' if conf >= .70 else 'faible'))
    if data.get('objet'):
        conf = .70 if _corrobore(data['objet']) else min(float(data.get('identification_confiance', 0)), .30)
        evidence.append(Evidence(source='vision', field='objet', value=data['objet'],
                                 confidence=conf, role='support' if conf >= .70 else 'faible'))

    for field in ('modele', 'reference'):
        candidate = data.get(f'{field}_candidate')
        if candidate:
            status = data.get(f'{field}_statut', 'a_verifier')
            conf = float(data.get(f'{field}_confiance_moteur', 0))
            evidence.append(Evidence(source='vision', field=f'{field}_candidate', value=candidate, confidence=conf, role='candidate'))
            if status != 'confirme':
                contradictions.append(f'{field.capitalize()} non confirmé indépendamment : {candidate}')

    for text in ocr_text[:15]:
        role = 'support' if any(similarity(text, data.get(f'{f}_candidate') or '') >= .82 for f in ('modele', 'reference')) else 'brut'
        evidence.append(Evidence(source='ocr', field='texte_visible', value=text, confidence=.65 if role == 'support' else .10, role=role))

    # V3.10 : preuves tarifaires pondérées (sources_tarifaires) — texte
    # normatif, nomenclature et avis de classement applicables à la date de
    # l'opération. Poids juridique -> confiance ; jamais une confirmation (§29).
    for preuve in (preuves_tarifaires or []):
        evidence.append(Evidence(
            source=str(preuve.get('source') or 'sources_tarifaires'),
            field=str(preuve.get('field') or 'classement'),
            value=str(preuve.get('value') or '')[:250],
            confidence=float(preuve.get('confidence') or 0.0),
            role=str(preuve.get('role') or 'faible'),
        ))

    if verification:
        for item in verification:
            if item.get('vu') is True and item.get('candidat'):
                evidence.append(Evidence(source='qwen_verification', field='candidat', value=str(item['candidat']), confidence=float(item.get('confiance', 0) or 0), role='support'))
            elif item.get('candidat'):
                contradictions.append(f"Vérification ciblée non concluante : {item['candidat']}")

    missing = []
    if not data.get('objet'):
        missing.append('nature de la marchandise')
    if not data.get('modele'):
        missing.append('modèle confirmé')
    if not data.get('reference'):
        missing.append('référence confirmée')
    if not data.get('matiere_composition'):
        missing.append('matière/composition')

    return AnalysisResponse(
        produit=ProductIdentification(**data),
        ocr_text=ocr_text,
        preuves=evidence,
        contradictions=unique(contradictions),
        informations_manquantes=unique(missing),
        meta=timings,
    )
