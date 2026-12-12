# V3.10.13 — montres connectées, audit des mappings, banc de photos figé

Suite du banc de 20 photos : le cas « montre connectée » sortait en 9102 alors
que les avis de classement disent autre chose, et trois mappings visaient le
mauvais chapitre sans que rien ne le signale.

## 1. Une montre connectée n'est plus « une montre » par défaut

Le moteur forçait `montre` + « connectée/smart/apple watch » → 9102. Les 19 061
avis de classement de `data/sources_tarifaires.sqlite` tranchent sur un autre
critère :

| Ce que fait la montre | Code de l'avis |
|---|---|
| émet et reçoit des appels sans téléphone (« appel direct ») | `8517 62 00` |
| communication absente ou accessoire (« ne permettant pas de rappeler le dernier numéro ») | `9102 12 00` |

Le moteur pose donc les **deux positions concurrentes à égalité** et la question
« la montre permet-elle d'émettre et de recevoir des appels sans téléphone ? ».
Si les preuves contiennent le critère (`appel`, `eSIM`, `GSM`, `4G`…), il
départage lui-même : `8517 62 00` à 0,60 contre `9102 12 00` à 0,45, statut
`candidat_dominant`, sans question inutile.

La concurrence est posée explicitement, sans passer par le scoring : le code
8517 62 ne cite pas le mot « montre », il serait écarté du champ faute de
correspondance.

## 2. Audit des mappings : trois chapitres faux

Nouveau test `tests/test_mappings.py` : pour chaque entrée de
`_OBJETS_VERS_CODES`, au moins un code du champ doit citer l'objet (ou un alias
de vocabulaire douanier déclaré explicitement — « casque » est une « coiffure
de sécurité », « fauteuil » un « siège »). Un champ muet sur l'objet est le
symptôme d'un chapitre faux.

Trois erreurs corrigées, toutes trouvées par cet audit :

- `scie` → 8202 (scies) au lieu de 8205 (outils de perçage) ;
- `clé` → 8204 (clés de serrage) ; `clé usb` → 8523 ;
- `brosse à dents` → 9603 (brosses) au lieu de 9608 (stylos).

Un second test vérifie que chaque alias déclaré existe réellement dans la
nomenclature : un alias inventé ne peut pas masquer un mauvais mapping.

## 3. Banc des 20 photos figé en pytest

`tests/test_banc_photos.py` rejoue le classement sur les preuves enregistrées
dans `data/test_20images/rapport.json` — objet, marque, légende, OCR — sans
relancer la vision ni l'OCR. 20 cas paramétrés avec la position attendue, plus
un test qui interdit toute proposition dont la désignation est une clause
d'origine ou de destination.

C'est la mesure qui manquait : jusqu'ici le seul contrôle était un rapport JSON
manuel, daté, qu'il fallait relire à la main.

## 🧪 Tests

`python -m pytest tests sources_tarifaires/tests` → **187 passed**
(15 + 2 + 21 nouveaux depuis la V3.10.11). Banc d'ambiguïtés : 4/12, mêmes
positions qu'avant — les corrections ne changent que le niveau de proposition.

## Reste à faire

`server/tariff/rti.py` conforte les codes proposés par les avis similaires mais
ne peut pas les **départager**. Le levier suivant : quand deux positions
concurrentes existent et qu'un avis traite d'un produit proche, c'est l'avis qui
désigne le dominant, numéro cité. Les 19 061 avis sont déjà indexés.
