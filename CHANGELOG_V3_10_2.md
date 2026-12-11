# V3.10.2 — Base de preuves tarifaires alimentée hors ligne (V3.10, §4)

**Date** : 11 décembre 2026

La couche `sources_tarifaires` était branchée dans la fusion (V3.10) mais sa base
ne contenait que trois lignes de démonstration : la fusion ne recevait donc
presque jamais de preuve réelle. Cette version remplit la base à partir de
l'extraction TARIC déjà présente dans `data/tariff/`, **sans aucun accès
réseau**, et rend le service utilisable avec ce volume (19 000 avis, 17 800
codes) : 1,6 s et 1 500 avis remontés par analyse avant, 0,5 s et 5 avis après.

## ✅ Nouveautés

### 1. Conversion de l'extraction TARIC locale (`sources_tarifaires/import_tarif_local.py`)

Nouveau module, rejouable hors ligne et idempotent (~30 s) :

```
python -m sources_tarifaires.import_sources depuis-tarif
```

| Source (`data/tariff/`) | Table alimentée | Volume |
|---|---|---|
| `nomenclature_fr.json` | `nomenclature` | 16 725 codes déclarables + 1 092 positions SH4 |
| `notes_cn_fr.json` | `textes_normatifs` + liaisons | 2 380 notes NENC, 18 441 liaisons |
| `ebti.sqlite` | `avis_classement` | 19 061 RTC (18 350 actifs, 3 037 sans code certain) |
| `fiscal.sqlite` | `mesures_taric` | 6 640 droits pays tiers |

- **Hiérarchie** : les positions (SH4) absentes de l'extraction déclarable sont
  créées avec la désignation officielle fournie pour chaque code (champ
  `position`) ; `code_parent` pointe vers le plus proche ancêtre réellement
  présent, aucun niveau intermédiaire n'est inventé.
- **Notes explicatives** : le champ `codes` des NENC est décomposé en listes
  (« 0101 29 10 et 0101 29 90 »), plages (« 0102 21 10 à 0102 29 99 ») et
  positions ; une note couvre la position et toutes ses sous-positions.
  Référence et date de début tirées du texte consolidé (NENC 52019XC0329(02),
  applicable au 31/10/2019).
- **RTC** : seules les positions certaines du masque sont utilisées, puis
  rattachées par cascade au code le plus spécifique existant (TARIC10 → NC8 →
  SH6) ; `est_actif` recalculé à la date du jour, `en_cache=0` puisque la base
  publique n'est pas un appel à l'API EBTI.
- **Mesures TARIC** : seules les mesures ERGA OMNES (géo 1011), type 103
  « droit de pays tiers », sont retenues — le modèle ne porte pas l'origine, et
  d'autres origines seraient indissociables une fois la colonne perdue. Deux
  mesures qui se contredisent au même niveau de spécificité sont écartées et
  comptées (`contradictoires`), jamais arbitrées.

### 2. Service dimensionné pour la base réelle (`sources_tarifaires/service.py`)

- **Préfiltre par sous-chaîne** : les 17 800 désignations et les descriptions de
  RTC (jusqu'à 2 000 caractères) ne sont tokenisées que si un mot de l'analyse y
  figure réellement — la première analyse passait de 8 s à 1,9 s de calcul.
- **Pertinence pondérée** : poids par rareté du mot (un mot présent dans
  des centaines de désignations ne classe rien), poids ×3 pour les mots de
  l'objet détecté (la marchandise) face aux qualificatifs de la description
  (« à manche en bois »), et normalisation par la longueur du libellé (une
  position fourre-tout ne cumule plus les mots communs).
- **Avis bornés** : `MAX_AVIS = 5`, avec exigence de deux mots utiles en commun
  (même seuil que `server/tariff/rti.py`) — sinon un seul mot commun ramenait
  1 500 avis par analyse.
- **Requêtes de colonnes** au lieu d'objets ORM : 450 ms d'hydratation en moins.

## 📋 Décisions de conception

- **Aucune donnée inventée** : quand la source ne dit rien (niveau non
  déclarable, code retiré de la nomenclature, mesures contradictoires), la ligne
  est omise ou son champ reste vide — jamais comblée par une valeur plausible.
- **Pas de datation par code** : l'extraction ne date pas chaque code, donc
  `date_debut_application` reste NULL (applicable depuis toujours au sens de
  `validite.filtre_validite`) plutôt que de recevoir la date de l'extraction,
  qui exclurait toute opération antérieure.
- **Lexique** : les descripteurs de légende viennent du lexique partagé
  (`server/tariff/lexique.py`, bug « couleur → 3207 »), mais pas les STOPWORDS
  de `server/tariff/search.py` : ils écartent des noms de produits (« montre » y
  est un mot de légende, une marchandise ici).
- **Préfiltre exact** : le pluriel simplifié conserve le radical comme préfixe
  du mot d'origine, ce qui garantit qu'aucun texte retenu par la tokenisation
  n'est écarté par le préfiltre.

## ⚠️ Points à connaître

- **La base est générée** (`data/sources_tarifaires.sqlite`, 21 Mo, ignorée par
  git) : à régénérer après chaque nouvelle extraction TARIC. L'ancienne base de
  démonstration est conservée en `data/sources_tarifaires.sqlite.bak`.
- **Notes des positions ancêtres** : les textes sont cherchés sur les codes
  candidats, pas sur leurs ancêtres — une note portant sur la position 8205 ne
  remonte pas quand le candidat est `8205 20 00`.
- **Le classement reste une preuve faible** (§29) : la recherche par mots ne
  sait pas distinguer le produit de ses attributs. Cas connus : « montre » →
  bracelets 9113 avant les montres 9102 ; « tasse » en céramique → cartons
  tasses 4823 avant la vaisselle 6914.
- **Coût** : ~0,5 s par analyse sur la base réelle (préfiltre et caches chauds),
  ~2 s à la première requête du processus.

## 🧪 Tests

`python -m pytest tests sources_tarifaires/tests` → **120 passed** (dont 6
nouveaux dans `sources_tarifaires/tests/test_import_tarif_local.py`).

Les nouveaux tests couvrent : niveaux et hiérarchie, création des positions sans
doublon, liaisons des notes (listes, plages, préfixes) avec référence et date,
rattachement des RTC masqués par cascade, déduplication et rejet des mesures
contradictoires, idempotence d'un import complet rejoué. Ils ont révélé un bug
réel : la date de début des notes n'était jamais renseignée (un objet `Match`
était passé au parseur au lieu du texte capturé).

La route `/api/v1/analysis` a été vérifiée de bout en bout sur la base réelle
(vision/OCR factices) : HTTP 200, 5 nomenclatures, 5 avis, textes NENC liés.
