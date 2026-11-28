<!-- Fichier généré par `uv run python -m investagents.report.build` depuis src/investagents/report/donnees_template.md : ne pas modifier à la main. -->
# Données du projet InvestAgents

*Ce document décrit chaque source (lien, licence, date de téléchargement), chaque traitement, ce
qui est versionné dans le dépôt et comment tout retélécharger. Les effectifs sont lus dans les
fichiers de résultats (`report/metrics.py`). Les dates de téléchargement sont celles des fichiers
locaux ; les formats ont été vérifiés par des appels réels, notés dans chaque script.*

## 1. Sources

| Source | Lien | Licence | Téléchargée le | Script |
| --- | --- | --- | --- | --- |
| **IEG World Bank Project Performance Ratings** : note de résultat de chaque projet (vérité terrain) | API FinancesOne, jeu DS00053 / ressource RS00055 : `https://datacatalogapi.worldbank.org/dexapps/fone/api/apiservice` | CC BY 4.0, © Banque mondiale | 2026-11-15 (instantané IEG du 13 novembre 2026) | `data/ieg.py` |
| **World Bank Projects API** : date d'approbation par le Conseil, région, instrument | `https://search.worldbank.org/api/v2/projects` | CC BY 4.0, © Banque mondiale | 2026-11-15 | `data/projects_api.py` |
| **Relevés des prêts IDA et IBRD** : montant initial de chaque prêt, pays | FinancesOne, IDA DS00001 / RS00001 ; IBRD DS00047 / RS00047 | CC BY 4.0, © Banque mondiale | 2026-11-15 | `data/amounts.py` |
| **World Development Indicators** (PIB par habitant, croissance, inflation, population, aide en % du RNB) et **CPIA** | `https://api.worldbank.org/v2` (source 2) | CC BY 4.0, © Banque mondiale | 2026-11-15 | `data/country_indicators.py` |
| **Worldwide Governance Indicators** (testés, non retenus) | fichier `WGI_CSV.zip` du DataBank de la Banque mondiale | CC BY 4.0, © Banque mondiale | 2026-11-15 | `data/country_indicators.py` |
| **Documents & Reports API** : liste des documents de chaque projet et texte des dossiers | `https://search.worldbank.org/api/v3/wds` (champ `txturl` pour le texte) | CC BY 4.0, © Banque mondiale | métadonnées le 2026-11-15 ; textes jusqu'au 2026-11-22 | `data/documents_api.py`, `data/corpus.py` |
| **GeoNames** : pays et capitales, pour le masquage | paquet Python `geonamescache` 3.0.2 (données GeoNames) | CC BY 4.0 | avec le paquet (`uv sync`) | `agents/masking.py` |
| **mledoze/countries** : noms de pays et adjectifs de nationalité (bloc E) | `https://github.com/mledoze/countries` | ODbL 1.0 | 2026-11-23 | `ml/country_terms.py` |
| **spaCy `en_core_web_sm` 3.8.0** : reconnaissance des lieux pour le masquage | `https://github.com/explosion/spacy-models` | MIT | avec `uv sync` | `agents/masking.py` |
| **Qwen2.5-7B-Instruct** (modèle de langage des agents, via Ollama sur Kaggle) | `https://ollama.com/library/qwen2.5` | Apache 2.0 | sur Kaggle, à chaque exécution | `kaggle/` |

Effectifs : 11 541 projets notés par l'IEG (succès ou échec connu) ; 8 260 avec un
dossier d'évaluation exploitable, daté avant l'approbation ; 26,8 % d'échecs dans ce
recensement.

## 2. Traitements

1. **Notes IEG → cible.** `failure = 1` si la note est MU, U ou HU (non satisfaisant), `0` si
   MS, S ou HS ; projets « Not Rated » exclus (`data/ieg.py`, `ml/features.py`).
2. **Filtre anti-fuite** (`data/leakage.py`, le seul endroit où l'on décide ce qu'un agent peut
   lire, couvert par des tests) : un document est gardé seulement si son type est sur une liste
   blanche (dossier d'évaluation : PAD, SAR, Program Document ; ou document ex ante plus court),
   s'il n'est ni sur la liste noire (rapports de fin de projet et revues IEG : ICR, ICRR, PPAR ;
   rapports de suivi ISR ; « Project Paper » de restructuration)
   ni porteur d'un mot suspect dans son titre, s'il est en anglais, et s'il est daté
   **strictement avant** l'approbation par le Conseil (à défaut, avant le 1er juillet de
   l'exercice d'approbation ; sinon rejeté). La tolérance de 31 jours n'existe que comme test de
   sensibilité.
3. **Corpus de texte** (`data/corpus.py`) : pour chaque projet, le dossier le plus récent parmi
   ceux qui passent le filtre ; les 150 000 premiers caractères servent au modèle texte.
4. **Sections clés et masquage** (`agents/sections.py`, `agents/masking.py`) : pour les agents,
   des extraits exacts du dossier (objectifs, description, risques, analyse économique, mise en
   œuvre, leçons) tenant en 8 000 caractères ; identifiants et nom du projet masqués ; noms de
   pays, capitales et lieux masqués par spaCy et des listes fixes (GeoNames, relevés IDA/IBRD,
   anciens noms). Le masquage réduit l'information pays sans la supprimer (limite écrite).
5. **Découpage** (`ml/split.py`) : d'abord le **coffre-fort** (projets évalués par l'IEG en 2025
   ou après, 700 projets notés), retiré avant toute autre opération ; puis, sur
   l'exercice d'approbation, entraînement ≤ 2007 (9 004), validation 2008–2011
   (1 243), test 2012–2017 (1 294) ; approbations ≥ 2018 écartées.
6. **Variables chiffrées** (`ml/features.py`, `data/amounts.py`, `data/country_indicators.py`) :
   uniquement des variables connues à l'approbation (région, secteur, instrument, type d'accord,
   exercice d'approbation, montant **à l'approbation** tiré des relevés IDA/IBRD, indicateurs WDI
   de l'année N − 2 au plus tard). Les colonnes IEG jugées après le projet sont interdites ; une
   garde (`assert_no_forbidden`) arrête le code si l'une d'elles entre dans les variables, et un
   test le vérifie.
7. **Jeux envoyés sur Kaggle** (`committee_run/build_dataset.py`, `extract/build_dataset.py`) :
   une clé opaque par projet (C0001…), la période et les phrases numérotées des sections
   masquées ; ni identifiant réel, ni nom, ni issue IEG. La correspondance clé → projet reste
   dans le dépôt (`experiments/blocC/sample.csv`, `experiments/blocD/sample.csv`).

## 3. Ce qui est versionné, et pourquoi

| Dans le dépôt (versionné) | Pourquoi |
| --- | --- |
| `experiments/**/*.json`, `*.csv`, `*.parquet` : résultats, prédictions au test (identifiant de projet, probabilité, issue), échantillons | petits fichiers ; ils suffisent à refaire le rapport, la vitrine et la démo sans rien retélécharger ni relancer de modèle |
| `experiments/blocC/kaggle_run1/results.jsonl`, `experiments/blocD/kaggle_*/results.jsonl` : sorties brutes des agents (arguments, notes, phrases citées) | le comité a tourné une fois, plusieurs heures sur GPU : ces sorties ne sont pas reproductibles à l'identique et servent de preuve ; les phrases citées sont de courts extraits de documents sous CC BY 4.0 |
| `experiments/blocE/country_terms.json` : liste figée des noms de pays et adjectifs | figée avant le calcul du bloc E (protocole) |
| `experiments/site/census.json` : comptes agrégés du recensement (année, échantillon, issue) | alimente le nuage de points de la vitrine ; aucun nom ni identifiant |
| `reports/`, `docs/` : rapports, figures, vitrine, captures | livrables, tous générés depuis les fichiers ci-dessus |

| Hors du dépôt (`.gitignore`) | Pourquoi |
| --- | --- |
| `data/raw/` : réponses brutes des API, textes des dossiers (environ 600 Mo compressés), indicateurs | volumineux et retéléchargeables avec les scripts ; le dépôt reste léger |
| `data/processed/` : tables Parquet intermédiaires, corpus de sections, jeux Kaggle | régénérés par les scripts à partir de `data/raw/` |
| journaux Kaggle (`experiments/**/ollama_*.log`) | volumineux, sans information de résultat |
| `.env`, clés d'API | secrets (aucune clé n'est nécessaire au projet) |

**Coffre-fort.** Aucun texte du coffre-fort n'a été lu pendant le développement ; à la fin, le
serveur de documents a refusé la plupart des téléchargements (erreur 403) : le modèle texte n'a été
mesuré que sur 78 projets, selon un protocole amendé et commité avant lecture.

## 4. Tout retélécharger et recalculer

Prérequis : Python 3.12 et `uv` ; `uv sync` installe aussi spaCy, son modèle anglais et
`geonamescache`. Aucune clé d'API n'est nécessaire.

```bash
uv sync
uv run python -m investagents.data.ieg                  # notes IEG -> data/processed/ieg_ratings.parquet
uv run python -m investagents.data.projects_api         # dates d'approbation -> projects.parquet
uv run python -m investagents.data.amounts              # montants à l'approbation (relevés IDA/IBRD)
uv run python -m investagents.data.country_indicators   # WDI / CPIA / WGI (année N − 2)
uv run python -m investagents.data.feasibility          # recensement des dossiers ex ante (faisabilité)
uv run python -m investagents.data.corpus               # textes des dossiers (plusieurs heures)
uv run python -m investagents.data.sections_corpus      # sections clés et masquage (spaCy)
uv run python -m investagents.report.site_data          # comptes du nuage de points de la vitrine
uv run python -m investagents.report.build              # rapport, résumé, vitrine, guide, script
```

Les modèles et les agents se relancent ensuite avec les commandes de chaque bloc (voir le README :
`ml/run_phase2.py`, `ml/run_blocB.py`, `committee_run/` et `extract/` pour Kaggle,
`ml/run_blocE.py`, `ml/run_vault.py`). Les étapes « test » refusent de se relancer si le
résultat existe déjà : le test ne se lit qu'une fois.

**Attention à la reproduction exacte.** Les API renvoient l'état du jour : un nouveau
téléchargement peut contenir des projets notés depuis (instantané IEG du 13 novembre 2026 ici),
des dates corrigées ou des documents ajoutés. Les résultats du dépôt correspondent aux fichiers
téléchargés aux dates ci-dessus.
