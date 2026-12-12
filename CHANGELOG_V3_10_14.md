# V3.10.14 — le moteur ne peut plus hésiter en silence

Question posée : « RITA pose-t-il une question dans tous les cas où il hésite ? »
La réponse mesurée était non. Ce n'est plus le cas.

## 1. Ce que le banc a montré

Sur les 20 photos, avant correction :

| Symptôme | Cas |
|---|---|
| plusieurs positions proposées, `questions` vide | ballon (4), clavier (2), marteau (5), table (3) |
| statut « candidats à départager » avec un seul candidat | raquette, smartphone, sac, valise, vélo |

Autrement dit, l'utilisateur voyait des codes concurrents sans savoir quoi
regarder, ou un statut qui annonçait une hésitation inexistante.

## 2. Règle appliquée

`_assurer_question_de_departage` s'applique à la sortie du moteur :

- **un seul candidat** → `candidat_dominant`, aucune question ;
- **second candidat à moins de `ECART_HESITATION` (0,15)** → question de
  départage obligatoire, statut `candidats_a_departager` ;
- **écart supérieur** → `candidat_dominant` : un candidat nettement devant
  (0,60 contre 0,26) est un choix, pas un doute.

Après correction : **13 hésitations, toutes accompagnées d'une question ; 2
choix tranchés, aucun muet ; 0 statut incohérent.**

## 3. Les avis de classement : cités, pas décideurs

L'idée initiale était de laisser le RTC le mieux recoupé départager. Mesuré sur
les 20 photos, le recoupement par mots communs ne le permet pas :

| cas | RTC sur le 1er | RTC sur le 2e | verdict |
|---|---|---|---|
| montre connectée | 9102 12 00 : 0 | 8517 62 00 : 2 (`FRBTIFR-BTI-2024-02131`) | correct |
| clavier | 8471 60 60 : 0 | 8471 30 00 : 2 (`FRBTIFR-BTI-2025-00348`) | **faux** — l'avis décrit une machine avec clavier et écran |

Un départage automatique se serait donc trompé une fois sur deux. Les avis sont
donc **cités dans la question**, avec leur nombre et une référence, sous la
mention « indicatif, à vérifier dans la décision » :

> Plusieurs positions restent possibles (8471 60 60, 8471 30 00) : quel critère
> de leurs désignations officielles permet de les départager ? Avis de
> classement (indicatif, à vérifier dans la décision) — 8471 60 60 : aucun avis
> similaire ; 8471 30 00 : 1 avis similaire(s), ex. FRBTIFR-BTI-2025-00348

`conforter` appelait le bonus avant la question : l'ordre a été inversé pour que
la question lise les avis. `server/tariff/rti.py` expose désormais
`rtc['recoupement']` (nombre de mots communs au meilleur avis), sans changer le
bonus de confiance ni le plafond.

## 🧪 Tests

`python -m pytest tests sources_tarifaires/tests` → **192 passed**
(`tests/test_questions.py` : 5 tests, dont l'invariant « aucune hésitation
muette sur les 20 photos » et le test qui interdit aux avis de trancher).

## Reste ouvert

Le recoupement par mots est trop grossier pour départager (mesuré ci-dessus). Un
départage automatique supposerait une similarité produit plus fine que le
partage de vocabulaire — embeddings sur la description de l'avis, ou
pondération par rareté des mots. À traiter comme un chantier à part, avec le
banc de photos comme juge.
