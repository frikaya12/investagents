# Bloc F : variantes du modèle texte (protocole, écrit et commité AVANT tout calcul)

*Rédigé le 28 novembre 2026, avant d'entraîner la moindre variante. Ce fichier ne sera pas
modifié après le calcul : tout écart au protocole sera écrit dans le rapport de résultats, avec
sa raison.*

## 1. Question

Le modèle texte officiel, **M1-texte**, est un TF-IDF sur les mots, plus une régression
logistique (C = 1, figé en phase 2). Il est le meilleur prédicteur du projet. Changer la
représentation du texte (n-grammes de mots, de caractères), la régularisation, ou ajouter les
variables chiffrées l'améliore-t-il ? Et que vaut M1-texte concrètement pour repérer les
projets les plus risqués ?

**M1-texte reste le résultat officiel, quoi qu'il arrive.** Le bloc F est **exploratoire** : le
test 2012–2017 a déjà été consulté pendant la phase 2, donc toute mesure au test est étiquetée
**« exploratoire, test déjà consulté »**.

## 2. Données (identiques à M1-texte et au bloc E)

- **Entraînement** : projets approuvés jusqu'en 2007 qui ont un dossier exploitable
  (5 810 projets, comme M1-texte).
- **Validation** : les 869 projets 2008–2011 du bloc B (ceux de la recalibration de Platt de
  M1-texte).
- **Test** : les 755 projets 2012–2017 du bloc B (`experiments/blocB/test_predictions.parquet`).
- Texte : les 150 000 premiers caractères du dossier (`models.TEXT_MAX_CHARS`), comme M1-texte,
  pour **toutes** les variantes.
- **Coffre-fort non touché** : aucun projet évalué en 2025 ou après n'entre dans aucun calcul.
  Le code vérifie qu'aucun identifiant du coffre-fort (`experiments/vault/predictions.parquet`)
  n'apparaît dans l'entraînement, la validation ou le test.

## 3. Les variantes (5, fixées ici)

Toutes sont entraînées sur l'entraînement seul (≤ 2007), avec une régression logistique
(`liblinear`, `max_iter = 2000`).

| Variante | Représentation | C |
| --- | --- | --- |
| **F1 · mots 1–2** | TF-IDF sur mots et paires de mots (`ngram_range = (1, 2)`), même filtre que M1-texte (lettres seulement, mots anglais vides retirés, `min_df = 5`, `max_df = 0,9`, `sublinear_tf`), `max_features = 100 000` | 1 |
| **F2 · caractères** | TF-IDF sur n-grammes de caractères (`char_wb`, 3 à 5), chiffres retirés avant (comme M1-texte, qui ne garde que des lettres), minuscules, `min_df = 5`, `max_df = 0,9`, `sublinear_tf`, `max_features = 100 000` | 1 |
| **F3 · petite grille de C** | exactement le TF-IDF de M1-texte ; C choisi sur la validation dans {0,5 ; 1 ; 2} (grille fine autour du C = 1 de la phase 2, dont la grille était {0,03 ; 0,1 ; 0,3 ; 1 ; 3}) | {0,5 ; 1 ; 2} |
| **F4 · texte + base+wdi** | TF-IDF de M1-texte **concaténé** aux variables chiffrées de M1 (`base+wdi`, même liste, mêmes gardes anti-fuite de `features.py`) : catégorielles en indicatrices (valeur manquante = catégorie), numériques imputées par la médiane de l'entraînement, plus un indicateur « manquant », puis centrées-réduites (paramètres appris sur l'entraînement) ; une seule régression logistique | 1 |
| **F5 · sans noms de pays** | TF-IDF de M1-texte sur le texte dont les noms de pays et adjectifs de nationalité sont retirés (liste figée du bloc E, `experiments/blocE/country_terms.json`, même fonction `country_pattern`) | 1 |

Pas d'autre variante, pas d'autre réglage. Si une variante ne peut pas être calculée (mémoire),
elle est déclarée « non calculée » dans le rapport, sans la remplacer par une autre.

## 4. Choix sur la validation seulement (règle écrite à l'avance)

1. Chaque variante prédit la validation ; on calcule son AUC-PR (classe « échec »).
   Pour F3, le C retenu est celui qui maximise l'AUC-PR de validation.
2. La **variante retenue** est celle qui a la meilleure AUC-PR de validation, **à condition**
   de dépasser l'AUC-PR de validation de M1-texte (0,355, `experiments/phase2/frozen.json`)
   d'au moins **0,010**. Sinon : **aucune variante retenue**.
3. Ce choix est écrit dans `experiments/blocF/selection.json` et **commité avant toute lecture
   des étiquettes du test**. L'étape de sélection calcule aussi les probabilités au test de
   chaque variante (entrées seulement), sans lire les étiquettes du test.

## 5. Mesure unique au test (exploratoire, test déjà consulté)

- Une seule exécution (le script refuse de recommencer si `experiments/blocF/results.json`
  existe).
- Probabilités recalibrées par Platt sur la validation (comme M1-texte ; l'AUC-PR et l'AUC-ROC
  n'en dépendent pas).
- **Toutes** les variantes sont rapportées, pas seulement la retenue : AUC-PR et AUC-ROC avec
  IC 95 % (bootstrap, 2 000 tirages, graine 51), et **écart apparié avec M1-texte** sur les
  mêmes 755 projets (AUC-PR et AUC-ROC, IC 95 %, bootstrap, 2 000 tirages, graine 52).
- Lecture : un écart apparié dont l'IC contient zéro est « pas d'apport mesurable ». Cinq
  variantes sont comparées : l'une peut sembler meilleure par hasard ; aucune correction n'est
  appliquée, d'où l'étiquette exploratoire.
- Même si une variante fait mieux au test, **M1-texte reste le résultat officiel** (le test a
  déjà été consulté, et le choix ne peut se faire que sur la validation).

## 6. Descriptif : qui sont les projets jugés les plus risqués ?

Sur les prédictions de M1-texte au test déjà calculées (`experiments/blocB/test_predictions.parquet`,
755 projets, aucun nouveau modèle) :

- on classe les projets du plus risqué au moins risqué (probabilité d'échec, ex aequo départagés
  par l'identifiant du projet) ;
- pour les **5 %, 10 % et 20 %** les plus risqués (38, 76 et 151 projets : arrondi de 5 %, 10 %
  et 20 % de 755), on calcule le **taux d'échec réel**, avec un IC 95 % de Wilson ;
- on le compare au **taux d'échec moyen** du test (0,216), en écart et en rapport (« lift »).

C'est une lecture descriptive d'un résultat déjà mesuré : elle ne sert à aucun choix.

## 7. Où vont les chiffres

Les résultats sont écrits dans `experiments/blocF/results.json` et
`reports/blocF_resultats.md` (générés par le script), puis lus par `report/metrics.py` pour le
rapport final, le résumé, la page Résultats de la démo et la vitrine. Aucun chiffre tapé à la
main.

Lancer : `uv run python -m investagents.ml.run_blocF --stage select`, commit de
`experiments/blocF/selection.json`, puis `uv run python -m investagents.ml.run_blocF --stage test`.
