import sys, json, time
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(); load_dotenv('.env.local', override=True)
sys.path.insert(0, '.')

from server.vision.select import analyze
from server.ocr.select import ocr_detailed
from server.vision.enrich import enrich_vision
from server.candidates.engine import search_candidates
from server.candidates.external import search_external
from server.candidates.merge import merge_candidate_sources, candidate_decision
from server.fusion.engine import fuse
from server.tariff.engine import propose_classement
from server.tariff.fiscal import taux_estime

attendus = {
    'chaussure_sport': ('chaussure', 'Nike'), 'smartphone': ('téléphone', 'Apple'),
    'montre': ('montre', 'Seiko'), 'marteau': ('marteau', None),
    'velo': ('vélo', None), 'casque_audio': ('casque audio', 'Sony'),
    'fauteuil': ('fauteuil', 'IKEA'), 'jouet_lego': ('jouet', 'Lego'),
    'clavier': ('clavier', 'Logitech'), 'sac': ('sac', 'Longchamp'),
    'lunettes': (None, 'Ray-Ban'), 'perceuse': ('perceuse', 'Bosch'),
    'table': ('table', None), 'ballon': ('ballon', 'Adidas'),
    'montre_connectee': ('montre', 'Apple'), 'enceinte': (None, 'JBL'),
    'imprimante': ('imprimante', 'HP'), 'valise': ('valise', 'Samsonite'),
    'raquette_tennis': ('raquette', 'Wilson'), 'casque_velo': ('casque', 'Giro'),
}

results = []
images = sorted(Path('data/test_20images').glob('*.jpg'))
print(f'ANALYSE_20_IMAGES_START n={len(images)}', flush=True)

for img in images:
    name = img.stem
    cat_att, marq_att = attendus.get(name, (None, None))
    t0 = time.time()
    try:
        vision = analyze(img)
        ocr = ocr_detailed(img)
        enrich_vision(vision['fast'], ocr.get('text', []))
        cands = search_candidates(vision['image'], vision['fast'], ocr.get('text', []), limit=5)
        ext = search_external(vision['fast'], ocr.get('text', []), query_image=vision['image'])
        merged = merge_candidate_sources(cands, ext.get('candidats') or [], vision['fast'])
        decision = candidate_decision(merged)
        timings = {'version': 'test20', 'temps_total': round(time.time()-t0, 1)}
        response = fuse(vision['fast'], ocr.get('text', []), timings, []).model_dump(mode='json')
        classement = propose_classement(response['produit'], vision['fast'].get('caption') or '', ocr.get('text', []))
        objet = vision['fast'].get('objet')
        marque = vision['fast'].get('marque')
        obj_ok = cat_att is None or (objet and cat_att.lower() in str(objet).lower())
        marque_ok = marq_att is None or (marque and marq_att.lower() in str(marque).lower())
        cl_statut = classement.get('statut')
        top3 = [{'code': c['code'], 'conf': c['confiance']} for c in (classement.get('candidats') or [])[:3]]
        droits = None
        if classement.get('candidats'):
            code_top = classement['candidats'][0].get('code')
            if code_top:
                try:
                    d = taux_estime(code_top, 'CN')
                    droits = d.get('taux_estime')
                except: pass
        results.append({'image': name, 'attendu': {'categorie': cat_att, 'marque': marq_att}, 'objet': objet, 'marque': marque, 'ocr': ocr.get('text', [])[:3], 'obj_ok': obj_ok, 'marque_ok': marque_ok, 'decision': decision.get('statut'), 'nb_candidats': len(merged), 'classement': cl_statut, 'top3': top3, 'taux_CN': droits, 'temps_s': round(time.time()-t0, 1), 'legende': (vision['fast'].get('caption') or '')[:120]})
        print(f'RESULT|{name}|obj={str(objet)[:30]}|marque={str(marque)[:15]}|obj_ok={obj_ok}|marq_ok={marque_ok}|cl={cl_statut}|t={round(time.time()-t0,1)}s', flush=True)
    except Exception as e:
        results.append({'image': name, 'erreur': f'{type(e).__name__}: {str(e)[:80]}'})
        print(f'ERREUR|{name}|{type(e).__name__}: {str(e)[:60]}', flush=True)

rapport = {'date': time.strftime('%Y-%m-%d %H:%M'), 'nb_images': len(images), 'resultats': results}
Path('data/test_20images/rapport.json').write_text(json.dumps(rapport, ensure_ascii=False, indent=2))

obj_ok = sum(1 for r in results if r.get('obj_ok'))
marque_ok = sum(1 for r in results if r.get('marque_ok'))
erreurs = sum(1 for r in results if 'erreur' in r)
from collections import Counter
stats = Counter(r.get('classement') for r in results if 'classement' in r)
print(f'ANALYSE_20_IMAGES_DONE|total={len(results)}|erreurs={erreurs}|obj_ok={obj_ok}|marque_ok={marque_ok}|classements={dict(stats)}', flush=True)
