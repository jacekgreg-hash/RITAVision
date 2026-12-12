# V3.10.12 — le classement ne descend plus sous ce que la photo prouve

Mesuré sur les 20 photos réelles : le moteur ne se trompait pas sur la nature
des objets, il descendait trop profond. Il proposait « Skis de fond » pour un
ballon, « du Sri Lanka ou de la Tunisie » pour un vélo, « destinés à des
aéronefs civils » pour une enceinte. Deux causes, deux corrections.

## 1. Le mapping objet → chapitre décidait de l'ordre

Dans `propose_classement`, le chemin qui part de la nature détectée
(`_OBJETS_VERS_CODES`) listait tous les codes du chapitre **par ordre
alphabétique** et prenait les cinq premiers. Pour « ballon », le premier code du
chapitre 9506 est 9506 11 10 « Skis de fond ».

Nouvelle fonction `rechercher_dans` dans `server/tariff/search.py` : le préfixe
délimite le champ, le scoring par désignation du moteur ordonne à l'intérieur.
Le pipeline de `rechercher` a été extrait en `_pipeline` pour être partagé — une
seule implémentation du scoring, comme pour la couche des sources.

## 2. Garde-fou de profondeur

Nouveau module `server/tariff/profondeur.py`. Un code n'est proposé que si la
fraction qui le sépare de sa position est attestée par les preuves. Trois cas de
repli, vers le générique de la sous-position (le CN8 en `00`) ou vers la
position HS4 :

- clause de **critère** non attestée : origine, destination, procédé, matière ;
- **aucun** mot de la fraction repris par les preuves — le code ne repose alors
  sur rien d'observé ;
- les frères d'un niveau replié sont regroupés sous `subdivisions`, avec une
  question par critère à trancher (§11, §31.3).

Exceptions assumées : les codes issus des **notes explicatives** (la note cite
elle-même le code, le critère est écrit) et les codes déjà au niveau générique.

À confiance égale, la fraction la plus courte départage : « Claviers »
(8471 60 60) avant « un clavier et un écran » (8471 30 00).

## 3. Quatre corrections de mapping révélées par le banc

- `lunettes de soleil` → 9004 (lunettes), plus 9003 (montures et parties) ;
- `fauteuil`, `chaise`, `canapé`, `siège` → 9401 (sièges) : la famille
  « meubles » les envoyait en 9403 « autres meubles en bois/métal » ;
- `raquette` de tennis → 9506 51 ; le mapping visait 9506 61, les **balles** de
  tennis ;
- nature vide ou générique (`outil`, `objet`, `appareil`) précisée par
  l'étiquette lue en OCR (`# PERCEUSE` → 8467, `# ENCEINTE` → 8518). Une nature
  déjà précise n'est jamais remplacée.

## Mesures — 20 photos, base TARIC réelle

| | avant | après |
|---|---|---|
| position SH4 juste | 15/20 | **18/20** |
| code à 6-8 chiffres juste | 3/20 | **9/20** |
| objet reconnu | 19/20 | 19/20 |
| marque reconnue | 18/20 | 18/20 |
| durée moyenne | 9,1 s | **7,5 s** |

Codes absurdes qui disparaissent : « Skis de fond », « Balles de tennis »,
« outils pneumatiques », « autos à pédales », « du Sri Lanka ou de la Tunisie »,
« destinés à des aéronefs civils ».

Restent faux, et c'est dit : « montre » sort en 9101 21 (boîtier en métal
précieux, matière inconnue), « montre connectée » en 9102 29 au lieu de
8517 62, et « sac à main » n'est proposé qu'à la position 4202.

## Tests

`python -m pytest tests sources_tarifaires/tests` → **164 passed**
(15 nouveaux dans `tests/test_profondeur.py`). Banc d'ambiguïtés
(`tools/banc_ambiguites.py`) : 4/12 avant comme après, **mêmes positions** —
seul le niveau de proposition change.
