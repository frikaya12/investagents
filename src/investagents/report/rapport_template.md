# InvestAgents : rapport final

*Projet de Machine Learning, sujet n°10 : « IA agentique pour la décision d'investissement
multicritère : évaluation et sélection de projets d'investissement ». Auteure : Aya (élève
ingénieure, data science / IA). Novembre 2026.*

*Ce document existe en trois versions identiques : `reports/rapport_final.md`, `docs/rapport.html`
(avec sommaire et glossaire cliquables) et `reports/rapport_final.pdf`. Les trois sont générées par
`uv run python -m investagents.report.build` à partir des fichiers de résultats du dépôt : aucun
chiffre n'est tapé à la main, et un test automatique vérifie que chaque chiffre correspond aux JSON
de résultats.*

## 0. Résumé en une page

> **En simple.** La Banque mondiale finance des milliers de projets ; {{fail_census}} des projets de notre
> recensement sont jugés en échec une fois terminés. Nous avons demandé à des agents d'IA de lire le dossier écrit *avant*
> le financement, de débattre du projet et de le noter, puis à un optimiseur de choisir quels
> projets financer avec un budget limité. Nous avons comparé tout cela à des modèles de machine
> learning classiques, sur des projets que personne n'avait regardés.

**La question.** Un comité d'agents d'IA qui lit les dossiers d'évaluation classe-t-il les projets
mieux qu'un modèle de machine learning classique ? Ses notes apportent-elles une information en
plus ?

**La méthode en 5 lignes.**

1. {{n_exploitable}} vrais projets de la Banque mondiale, avec la note finale de l'[[IEG]]
   (succès ou échec) comme vérité terrain.
2. Des règles anti-fuite strictes : seuls des documents datés *avant* l'approbation, noms masqués,
   [[découpage temporel]] (on apprend sur le passé, on teste sur l'avenir).
3. Des modèles de référence : [[gradient boosting]] sur des variables chiffrées, et
   [[TF-IDF]] + [[régression logistique]] sur le texte du dossier.
4. Deux familles d'[[agent|agents]] : des *juges* (débat Pour / Contre, critique, Juge sur 5
   critères) et des *extracteurs* (19 facteurs de risque factuels avec citations).
5. Un optimiseur ([[sac à dos (CP-SAT)]]) qui choisit un portefeuille sous budget, testé contre
   des portefeuilles tirés au hasard.

**Les 5 résultats clés.**

1. **Le ML prédit l'échec, mais faiblement.** Le meilleur modèle (texte du dossier) obtient une
   [[AUC-PR]] de {{m1t_aucpr}} au test, contre {{base_test_text}} pour le hasard. Sur des données
   neuves (le [[coffre-fort]]), le modèle à variables chiffrées tombe au niveau du hasard.
2. **Les agents juges n'ajoutent pas d'information prédictive.** Leurs 5 notes ne prédisent pas
   l'échec ({{c_m3_aucpr}} contre un taux de base de {{c_base}}).
3. **Les agents extracteurs produisent des facteurs lisibles et un peu prédictifs**
   (écart avec le hasard : {{m5_minus_m0}}), mais n'apportent rien de plus que le texte complet
   ({{m6_minus_text}}).
4. **Les agents justifient chaque décision avec des sources vérifiées** :
   {{com_quotes_pct}} des citations retrouvées mot pour mot, {{rec_recognized}} projet reconnu
   de mémoire.
5. **La sélection sous budget bat le hasard** au test ({{pf25_share}} de projets réussis contre
   {{pf25_random}}, {{pf25_p}}), grâce aux probabilités du ML et non à la taille des projets.

**Conclusion.** *Le ML prédit faiblement ; les agents justifient chaque décision avec des sources
vérifiées et extraient des facteurs de risque lisibles et prédictifs, mais n'ajoutent rien au texte
complet.* Le résultat principal est donc **négatif** pour la question de recherche, et
**positif** pour l'explication des décisions.

## 1. Contexte

> **En simple.** Choisir des projets à financer, c'est décider sous incertitude, avec plusieurs
> critères et un budget. Le sujet demande si des agents d'IA peuvent aider à *évaluer* les projets
> puis à les *sélectionner*. Nous avons pris de vrais projets dont on connaît la fin pour pouvoir
> vérifier.

**En technique.** La Banque mondiale finance chaque année des centaines de projets de
développement (infrastructures, éducation, santé, réformes). Chaque projet est décrit, avant son
approbation, par un dossier d'évaluation (PAD, SAR). Une fois le projet clos, l'évaluation
indépendante de la Banque (IEG) lui attribue une note de résultat, de « très satisfaisant » à
« très insatisfaisant » ; {{fail_census}} des projets de notre recensement sont jugés en échec.
Ces notes publiques (CC BY 4.0) permettent ce que la plupart des travaux sur les agents d'IA ne
permettent pas : **vérifier**, sur des issues réelles, si le jugement des agents porté au moment
de la décision aurait été le bon. Les modèles de langage (LLM) savent lire et argumenter sur de
longs documents ; la question est de savoir si cela aide à décider mieux qu'un modèle de machine
learning classique, et à quel prix en transparence et en coût.

## 2. Problématique et objectifs

> **En simple.** Le comité d'agents fait-il mieux qu'un modèle classique pour repérer les projets
> qui échoueront, et ses notes ajoutent-elles quelque chose ? Nous voulons évaluer, sélectionner
> sous budget, et expliquer chaque décision.

**En technique.** Le sujet se décompose mot par mot :

| Mot de l'énoncé | Ce que nous avons construit |
| --- | --- |
| **IA agentique** | Un comité de [[LLM]] à rôles (avocat Pour, avocat Contre, critique, Juge) orchestré par [[LangGraph]], et des agents extracteurs de facteurs (sections 8 et 9). |
| **Décision d'investissement** | Choisir quels projets financer sous un budget fixé (section 11). |
| **Multicritère** | 5 critères inspirés des [[critères OCDE-CAD]] : pertinence, efficience économique, faisabilité, risque, impact et durabilité ; combinés avec la probabilité de réussite par la [[frontière α]] (section 11). |
| **Évaluation** | Prédire, avant l'approbation, si un projet sera en échec selon l'IEG (sections 7 à 10). |
| **Sélection** | Sac à dos exact sous budget avec plafond par pays, comparé au hasard (section 11). |

**Problématique (question de recherche).** Le comité d'agents classe-t-il les projets mieux qu'un
gradient boosting sur variables structurées ou qu'un modèle de texte simple ? Ses notes apportent-
elles une information en plus ? Vérité terrain : la note de résultat de l'IEG, binarisée en
*succès* (HS, S, MS) contre *échec* (MU, U, HU).

**Objectifs.**

1. **Évaluer** : prédire, avec les seules informations disponibles avant l'approbation, le risque
   d'échec de chaque projet, et le mesurer honnêtement (découpage temporel, coffre-fort).
2. **Sélectionner** : choisir un portefeuille sous budget, en combinant la probabilité de réussite
   et les cinq critères du comité, et comparer ce choix au hasard.
3. **Expliquer** : justifier chaque note et chaque facteur par des phrases du dossier, vérifiées
   automatiquement.
4. **Mesurer l'apport des agents** : comparer, sur les mêmes projets, les modèles avec et sans les
   sorties des agents (écarts appariés).

@@fig:pipeline@@

*Ce qu'il faut retenir : chaque étape alimente la suivante, et la vérité terrain (la note IEG)
n'est jamais montrée aux agents ni aux modèles avant l'évaluation.*


## 3. Fondements théoriques

> **En simple.** Le projet assemble des outils connus : des agents de langage qui débattent, des
> modèles de machine learning classiques, une correction des probabilités, des mesures de qualité
> adaptées aux événements rares, et un optimiseur exact pour choisir sous budget.

**En technique.**

**3.1 Agents LLM et débat multi-agents.** Un [[agent]] est ici un [[LLM]] auquel on donne un rôle,
des outils et une sortie structurée [5]. Le débat entre agents (un avocat Pour, un avocat Contre,
un juge) vise à obtenir de meilleures réponses en forçant la confrontation d'arguments : l'idée
remonte au « débat » comme mécanisme de supervision [1] et a été montrée utile pour la justesse
des réponses de LLM [2, 3]. Le rôle de juge confié à un LLM a ses biais connus (préférence pour la
première réponse, pour la longueur) [4] : d'où notre grille à ancres et la vérification des
citations par Python. Notre comité adapte les prompts de DIALECTIC (licence MIT) [6].

**3.2 TF-IDF et régression logistique.** Le [[TF-IDF]] pondère chaque mot par sa fréquence dans le
document et sa rareté dans le corpus [7, 8] ; la [[régression logistique]] apprend un poids par mot
et donne une probabilité, avec une pénalité (paramètre C) qui limite le sur-apprentissage [9].

**3.3 Gradient boosting.** Le [[gradient boosting]] ajoute des arbres de décision courts, chacun
corrigeant les erreurs des précédents [10] ; l'implémentation par histogrammes de scikit-learn
suit LightGBM [11].

**3.4 Calibration de Platt.** Une probabilité est « calibrée » si, parmi les projets annoncés à
20 % de risque, environ 20 % échouent. La [[calibration de Platt]] ajuste une régression logistique
sur le score du modèle [12, 13] ; nous l'apprenons sur la validation seulement. L'[[ECE]] mesure
l'écart restant [14].

**3.5 AUC-PR, AUC-ROC et bootstrap.** L'[[AUC-ROC]] mesure la probabilité qu'un projet en échec soit
classé plus risqué qu'un projet réussi (0,5 = hasard) [15]. L'[[AUC-PR]] résume la précision parmi
les projets classés les plus risqués ; plus informative quand la classe d'intérêt est rare, elle
vaut le taux de base pour un classement au hasard [16, 17]. Les intervalles de confiance et les
[[écart apparié|écarts appariés]] sont obtenus par [[intervalle de confiance bootstrap|bootstrap]] :
on rééchantillonne les projets avec remise [18].

**3.6 Sac à dos et CP-SAT.** Choisir des projets de coûts différents sous un budget est un
problème de [[sac à dos (CP-SAT)|sac à dos]] [19] ; nous le résolvons exactement avec le solveur
CP-SAT d'OR-Tools [20], avec un plafond par pays.

**3.7 Critères OCDE-CAD.** Les [[critères OCDE-CAD]] (pertinence, cohérence, efficacité, efficience,
impact, durabilité) structurent l'évaluation des projets de développement [21]. Notre comité en
retient cinq, inspirés de ces critères [21] et adaptés à un jugement ex ante : pertinence, efficience économique, faisabilité,
risque, impact et durabilité.

## 4. Méthodologie : données

> **En simple.** Pour chaque projet, nous avons la note finale de l'évaluateur indépendant de la
> Banque mondiale, et le dossier écrit avant le financement. Nous cherchons à prédire les échecs,
> qui sont minoritaires.

**En technique.**

- **Notes IEG** (licence CC BY 4.0) : note de résultat de chaque projet évalué. Cible
  `failure = 1` si MU, U ou HU (classe minoritaire).
- **Dossiers ex ante** ([[PAD]] ou *Staff Appraisal Report*) : World Bank Documents & Reports API,
  en anglais, texte d'au moins 10 000 caractères, daté strictement avant l'approbation.
- **Recensement (phase 1)** : {{n_exploitable}} projets notés ont un dossier exploitable
  (seuil go / no-go : 300), dont {{n_fail_exploitable}} en échec.
- **Variables structurées** (pour M1) : région, pratique et secteur, type d'instrument et
  d'accord, exercice d'approbation, montant à l'approbation (relevés IDA/IBRD, jamais le montant
  actuel), indicateurs pays (WDI). {{n_rated}} projets notés
  avec ces variables : {{n_train}} pour l'entraînement, {{n_valid}} pour la validation, {{n_test}}
  pour le test.
- **Avec texte** (pour M1-texte) : {{n_text_train}} / {{n_text_valid}} / {{n_text_test}}.
- **Dérive** : le taux d'échec baisse avec le temps, {{fail_train}} à l'entraînement, {{fail_valid}}
  en validation, {{fail_test}} au test, {{vault_fail}} sur le coffre-fort. C'est un
  [[décalage de domaine]], corrigé par recalibration sur la validation.

## 5. Méthodologie : anti-fuite

> **En simple.** Un modèle qui « voit l'avenir » a des scores trop beaux et inutiles. Nous avons
> donc interdit tout document écrit après l'approbation, masqué les noms des projets, et vérifié que
> le LLM ne reconnaissait pas les projets de mémoire.

**En technique.** La [[fuite de données]] est la première menace d'un tel projet. Quatre barrières :

1. **Dates.** Seuls les documents datés *strictement avant* l'approbation (filtre unique
   `src/investagents/data/leakage.py`, couvert par des tests). Jamais d'ICR, d'ICRR ou de PPAR
   (rapports de fin de projet). La tolérance de 31 jours n'existe que comme test de sensibilité.
2. **Colonnes interdites.** Les variables IEG post-projet sont refusées par
   `assert_no_forbidden` (`src/investagents/ml/features.py`) : `quality_at_entry`,
   `bank_performance`, `quality_of_supervision`, `me_quality`, `final_closing_fy` et toute colonne
   `evaluation_*`. Un test échoue si l'une d'elles entre dans les variables.
3. **Masquage.** Noms et identifiants de projets masqués côté agents ; noms de pays et de lieux
   masqués (spaCy + listes GeoNames) dans le texte montré aux agents. Pas d'accès au web pour les
   agents. Le texte des documents est traité comme une donnée, jamais comme une instruction.
4. **[[test de reconnaissance|Test de reconnaissance]].** Sur {{rec_n}} dossiers masqués, on
   demande au LLM s'il reconnaît le projet : {{rec_recognized}} projet reconnu, {{rec_rating}}
   note IEG proposée.

## 6. Méthodologie : protocole d'évaluation

> **En simple.** On règle les modèles sur une période, on les note une seule fois sur une période
> plus récente, et un dernier paquet de projets reste sous clé jusqu'à la fin. Chaque règle a été
> enregistrée dans git *avant* de voir les résultats : les identifiants de commits en sont la preuve.

**En technique.**

- **[[découpage temporel|Découpage temporel]]** sur l'exercice d'approbation : entraînement
  ≤ 2007, validation 2008–2011, test 2012–2017.
- **Validation pour régler** : tous les hyperparamètres, l'objectif de sélection et les choix de
  codage sont faits sur la validation, souvent par [[validation croisée]].
- **Test une seule fois** : chaque modèle est figé (fichier `*_frozen.json` commité), puis évalué
  une fois sur le test, avec [[intervalle de confiance bootstrap|IC bootstrap]] à 95 % et
  [[écart apparié|écarts appariés]].
- **Coffre-fort** : projets évalués par l'IEG en exercice ≥ 2025, ouverts une seule fois à la fin.

**Preuves dans l'historique git** (règle commitée → résultat commité) :

| Étape | Règle figée avant le résultat | Résultat |
| --- | --- | --- |
| Filtre anti-fuite | `7ac3f95` | — |
| Split temporel et coffre-fort | `ab4fd2d` | — |
| M1 et M1-texte (phase 2) | `c8974e6`, `9fbad94` | `cc0cac1` |
| Objectif de sélection | `eb73040` (choisi sur la validation) | `eb73040` (test une fois) |
| M1-texte du bloc B | `fe7a113` | `fe7a113` |
| M3 / M4 (notes du Juge) | `3e5f2de` | `024d6b5` |
| Coffre-fort | `ab9150e`, amendement `a572980` | `ead4cbe` |
| Grille des 19 facteurs | `ddd4cb1` | — |
| Pilote du bloc D | critères dans `d990604` | `2864354` |
| M5 / M6 | `3bf9e25` (codage), `106c3f0` (seuils), `a3ccb07` (réglage) | `43180e4` |
| Part du pays (bloc E) | `ef29775` (liste, modèle, règle de conclusion) | commit suivant |

Deux lignes ont la règle et le résultat dans le même commit (objectif, bloc B) : le script
enchaîne le choix sur la validation puis l'évaluation unique, sans retour en arrière possible.

## 7. Résultats : modèles ML

> **En simple.** M0 répond toujours « taux moyen d'échec » : c'est le plancher. M1 utilise des
> chiffres sur le projet et le pays. M1-texte lit les mots du dossier. Une petite correction finale
> rend leurs probabilités honnêtes.

**En technique.**

- **M0** : prédit le [[taux de base]] pour tous les projets (AUC-PR = taux de base).
- **M1** : [[gradient boosting]] (`HistGradientBoostingClassifier`) sur variables structurées ex
  ante (jeu `{{m1_features}}`). AUC-PR {{m1_valid_aucpr}} en validation ; au test,
  {{m1_aucpr}} contre {{m0_aucpr}} pour M0 ; écart apparié {{m1_minus_m0}} ;
  [[test de permutation]] : {{m1_perm_p}}. [[AUC-ROC]] {{m1_aucroc}}.
- **M1-texte** : [[TF-IDF]] du dossier complet + [[régression logistique]] (C = 1, réglé sur la
  validation, AUC-PR {{m1t_valid_aucpr}}). Au test (projets avec texte, n = {{n_test_text}}) :
  {{m1t_aucpr}} contre {{m1_on_text_aucpr}} pour M1 sur les mêmes projets et {{base_test_text}}
  pour le hasard. Écart M1-texte − M1 : {{m1t_minus_m1}}. Fort
  [[sur-apprentissage]] (AUC-PR {{m1t_train_aucpr}} à l'entraînement), contenu par la
  régularisation.
- **Le pays revient par le texte.** Les mots les plus influents sont souvent des noms de pays. Sur
  la validation, masquer les lieux ne coûte qu'environ 0,01 d'AUC-PR : l'essentiel du signal ne
  vient pas de l'identité du pays.
- **[[calibration de Platt|Calibration de Platt]]** apprise sur la validation seulement :
  [[ECE]] {{ece_before}} → {{ece_after}}, [[Brier]] {{brier_before}} → {{brier_after}}. Elle
  corrige la dérive avant la sélection sous budget.

## 8. Résultats : agents juges (bloc C)

> **En simple.** Pour chaque projet, deux agents plaident Pour et Contre sur 5 critères en citant
> des phrases du dossier ; un critique juge leurs arguments ; ils se corrigent ; un Juge note.
> Python vérifie que chaque phrase citée existe. Le comité est fiable et transparent, mais ses notes
> ne prédisent pas l'échec.

**En technique.** Graphe [[LangGraph]], sorties JSON validées par Pydantic, prompts adaptés de
DIALECTIC (licence MIT), [[LLM]] Qwen2.5 7B via Ollama, sur 2 GPU T4 gratuits (Kaggle), 0 €, aucune API payante.

@@fig:comite@@

*Ce qu'il faut retenir : chaque note du Juge s'appuie sur des arguments qui citent le dossier par
numéros de phrases, et Python vérifie les citations ; aucun chiffre ne vient du LLM.*

- **Fiabilité.** {{com_judged}} projets notés ({{c_n_valid}} de validation, {{c_n_test}} de test),
  {{com_errors}} erreur, {{com_seconds}} par projet. [[citation vérifiée|Citations vérifiées]] :
  {{com_quotes}} retrouvées mot pour mot ({{com_quotes_pct}}).
- **Débat utile.** Le critique juge {{critic_weak}} des arguments faibles et {{critic_unsupported}}
  non étayés ; {{args_rewritten}} des arguments sont réécrits au raffinement.
- **Notes dispersées.** Grille à ancres (exemples de notes 2, 5 et 8 par critère) : écart-type de
  {{score_std_range}} selon le critère, au plus {{share_ge9_max}} de notes ≥ 9. Corrélation
  moyenne entre critères : {{score_corr}} (les critères mesurent des choses différentes).
- **M3** (régression logistique sur les 5 notes, réglée sur la validation) : AUC-PR
  {{c_m3_aucpr}} au test, taux de base {{c_base}} ; écart M3 − M0 : {{m3_minus_m0}}. Sur la
  validation, l'AUC-ROC de chaque critère va de {{judge_valid_auc_range}}.
- **M4** (texte + 5 notes) : écart M4 − texte {{m4_minus_text}}.
- **M7** (texte + verdicts du critique + réécritures + TF-IDF des arguments Contre) : écart
  M7 − texte {{m7_minus_text}} ; la validation croisée annonçait l'inverse ({{m7_cv}} contre
  {{m7_cv_text}} pour le texte seul).

## 9. Résultats : agents extracteurs (bloc D)

> **En simple.** Un autre agent lit le dossier et répond à 19 questions factuelles (combien de
> composantes ? une réinstallation de populations est-elle prévue ? l'agence a-t-elle une capacité
> faible ?), chaque réponse avec une citation, « non trouvé » étant permis. Ces facteurs prédisent
> un peu l'échec, mais pas mieux que le texte complet.

**En technique.**

- **Grille figée** (commit `ddd4cb1`, empreinte SHA-256 testée) de 19 facteurs : composantes,
  agences d'exécution, cofinanceurs, première opération, deuxième phase, réforme à adopter,
  catégorie environnementale, note de risque globale, risque fiduciaire, valeurs de référence,
  leçons d'un projet en difficulté, fragilité / conflit, capacité faible, fonds de contrepartie,
  réinstallation, exécution décentralisée, projet pilote, risque politique, rentabilité
  économique chiffrée.
- **Un appel par dossier** sur des phrases présélectionnées en Python dans le dossier complet ;
  citations par numéros ; les nombres sont comptés en Python.
- **Pilote** ({{d_pilot_n}} projets, critères fixés avant) : citations valides {{d_pilot_cit}},
  {{d_pilot_s}} par projet, {{d_pilot_factors}} facteurs trouvés dans plus de 30 % des dossiers.
- **Contrôle d'exactitude** (pilote, facteurs vérifiables à la main) : catégorie
  environnementale {{d_acc_env}}, note de risque {{d_acc_risk}}. « Première opération » (1 juste
  sur 3) a été exclue avant tout réglage.
- **Passage complet** : {{d_full_n}} dossiers, {{d_full_err}} erreur, citations valides
  {{d_full_cit}}, {{d_full_s}} par projet ; « nettement pire que le pilote » selon des seuils fixés
  avant : {{d_full_much_worse}}. Table clé → projet vérifiée : {{d_mapping}} correspondances
  exactes.
- **M5** (19 facteurs seuls) et **M6** (logit de M1-texte + facteurs) : régressions logistiques
  réglées par validation croisée sur {{d_n_valid}} projets de validation (C = {{d_C}}). Validation
  croisée : M5 {{d_cv_m5}}, M6 {{d_cv_m6}}, texte seul {{d_cv_text}}.
- **Test** (n = {{d_n_test}}, taux de base {{d_base}}) : M1-texte {{d_texte_aucpr}}, M5
  {{d_m5_aucpr}}, M6 {{d_m6_aucpr}}. Écarts appariés : **M5 − M0 = {{m5_minus_m0}}** (AUC-ROC
  {{m5_minus_m0_roc}}) ; **M6 − M1-texte = {{m6_minus_text}}**.

@@fig:poids@@

*Ce qu'il faut retenir : les facteurs associés à plus d'échecs sont la réinstallation de
populations, le nombre de cofinanceurs, une deuxième phase, la catégorie environnementale A et une
agence à capacité faible ; les poids sont petits (forte régularisation) et se lisent comme des
tendances, pas comme des effets causaux.*

## 10. Résultats : ce qui prédit vraiment l'échec, la part du pays (bloc E)

> **En simple.** Les mots qui pèsent le plus dans le modèle de texte sont souvent des noms de
> pays. Le modèle prédit-il l'échec parce qu'il reconnaît le pays ? Nous avons retiré tous les
> noms de pays et adjectifs de nationalité des dossiers, réentraîné le même modèle, et mesuré une
> seule fois : la performance ne bouge presque pas.

**En technique.** Protocole commité avant tout résultat (`reports/blocE_pays_protocole.md`, commit
`ef29775`) ; rapport complet : `reports/blocE_pays.md`.

- Liste figée de noms de pays et d'adjectifs de nationalité (colonne pays + liste standard
  mledoze/countries + anciens noms), construite sans regarder les poids du modèle ; régions
  exclues par règle.
- M1-texte identique (TF-IDF, C = 1, même Platt), réentraîné sur ≤ 2007 sans ces mots ; contrôle
  de reproduction du modèle d'origine : écart {{e_repro}}. Mesure unique sur les mêmes
  {{e_n_test}} projets du test.

| Mesure | Valeur [IC 95 %] |
| --- | --- |
| M1-texte d'origine : AUC-PR / AUC-ROC | {{e_orig_aucpr}} / {{e_orig_aucroc}} |
| Sans noms de pays ni adjectifs : AUC-PR / AUC-ROC | {{e_nc_aucpr}} / {{e_nc_aucroc}} |
| Écart apparié (sans pays − d'origine) : AUC-PR / AUC-ROC | {{e_diff_aucpr}} / {{e_diff_aucroc}} |
| Part du gain au-dessus du hasard perdue | {{e_share_lost}} |
| Mots « pays » ou « adjectif de pays » parmi les 100 mots les plus lourds | {{e_top100_share}} |
| Facteurs extraits dont l'effet seul exclut zéro (validation, {{e_n_valid_factors}} projets) | {{e_n_factors_sig}} sur {{e_n_factors}} |

- **Verdict selon la règle fixée à l'avance : le signal vient {{e_verdict}}.**
- **Nuance.** Les noms de pays sont parmi les mots les plus lourds du modèle d'origine, mais le
  modèle n'en dépend pas : d'autres mots portent l'information. Certains trahissent encore le pays
  (« nairobi », « africa », « sofide », « rs ») : supprimer les noms ne supprime pas toute
  l'information géographique.
- **Ce qu'on peut dire :** le texte ne prédit pas l'échec seulement parce qu'il nomme le pays.
  **Ce qu'on ne peut pas dire :** que le pays ne joue aucun rôle.
- Les facteurs extraits, pris un par un sur la validation, ont des effets de quelques points avec
  des intervalles larges ; c'est leur combinaison (M5) qui porte un signal faible.

## 11. Résultats : décision multicritère et sélection

> **En simple.** Avec un budget limité, on choisit le panier de projets qui maximise les chances de
> réussite pondérées par leur coût. On peut aussi donner du poids aux notes du comité : un curseur
> α règle l'équilibre entre « chances de réussite » et « qualité selon le comité ».

**En technique.**

- **[[sac à dos (CP-SAT)|Sac à dos]]** exact (OR-Tools CP-SAT), une sélection par cohorte annuelle,
  au plus 25 % du budget par pays. **Objectif figé : maximiser Σ p × coût**, choisi sur la
  validation. L'objectif initial Σ p ne battait pas le hasard ({{pf25_initial_p}} de projets
  réussis à 25 % du budget, {{pf25_initial_p_p}}).
- **Backtest au test** (pool de {{pf_n_pool}} projets, 25 % du budget, {{pf25_n}} projets choisis) :
  {{pf25}} de projets réussis, contre {{pf25_random}} en moyenne pour des portefeuilles tirés au
  hasard ({{pf25_p}}). À 50 % du budget : {{pf50_share}} ({{pf50_p}}).
- **Contrôle M0** (taille des projets seule, même objectif) : {{pf25_m0}} ({{pf25_m0_p}}). Le gain
  vient donc des probabilités du ML.
- **Bloc D** (pool de {{bt_n_pool}} projets) : M6 {{bt_m6}} ({{bt_m6_p}}), M1-texte {{bt_text}}
  ({{bt_text_p}}), hasard {{bt_random}}. Cet écart M6 / M1-texte n'est pas interprétable (limite 3).

@@fig:backtest@@

*Ce qu'il faut retenir : le portefeuille M1-texte sort de la zone des 95 % de portefeuilles tirés
au hasard ({{pf25_random_band}}), le contrôle M0 y reste ; l'écart entre M6 et M1-texte au bloc D
est du même ordre que l'instabilité du backtest.*

- **[[frontière α|Frontière α]]** : score = α × probabilité de réussite + (1 − α) × moyenne des 5
  notes / 10 ; α ∈ {1 ; 0,75 ; 0,5 ; 0,25 ; 0} fixés à l'avance ; ~300 projets notés par période.
  - De α = 1 à α = 0, la note d'impact du portefeuille augmente de {{frt_impact_gain}} point au
    test ({{frv_impact_gain}} en validation).
  - Coût en réussite : {{frv_success_change}} en validation ({{frv_1_0}} → {{frv_0_0}}) ; au test,
    écarts dans le bruit : {{frt_1_0}} (α = 1), {{frt_0_5}} (α = 0,5), {{frt_0_0}} (α = 0), hasard
    {{frt_random}}.
  - Le gain en notes est vrai par construction (les notes servent à choisir) : il dit que le
    portefeuille suit mieux le jugement du comité, pas que les projets auront plus d'impact.
  - **Aucun α n'est recommandé à partir du test.** Le choix de α revient au décideur ; la démo le
    permet sur les projets de validation.

@@fig:frontiere@@

*Ce qu'il faut retenir : donner du poids au comité augmente la note d'impact du portefeuille ; en
validation, cela coûte des projets réussis, au test l'effet n'est pas mesurable.*

## 12. Résultats : métriques finales

> **En simple.** Toutes les mesures du projet, chacune avec sa fourchette d'incertitude, la
> référence à battre et ce qu'elle prouve vraiment.

**En technique.** IC à 95 % par bootstrap (2 000 tirages). AUC sur la classe « échec ».

| # | Métrique | Valeur [IC 95 %] | Référence | Ce que ça prouve |
| --- | --- | --- | --- | --- |
| 1 | Projets exploitables (dossier ex ante daté avant l'approbation) | {{n_exploitable}} | seuil 300 | Le projet est faisable sur de vraies données. |
| 2 | M1, AUC-PR, test (n = {{n_test}}) | {{m1_aucpr}} | M0 {{m0_aucpr}} | Les variables chiffrées prédisent un peu ({{m1_minus_m0}}). |
| 3 | M1-texte, AUC-PR, test (n = {{n_test_text}}) | {{m1t_aucpr}} | M1 {{m1_on_text_aucpr}} ; M0 {{base_test_text}} | Le texte du dossier est le meilleur signal… |
| 4 | M1-texte − M1, AUC-PR (apparié) | {{m1t_minus_m1}} | 0 | … et apporte plus que les variables chiffrées. |
| 5 | Coffre-fort : M1, AUC-PR (n = {{vault_n}}) | {{vault_m1_aucpr}} | M0 {{vault_m0_aucpr}} | Sur données neuves, M1 ne prédit plus ({{vault_m1_minus_m0}}). |
| 6 | Coffre-fort : M1-texte − M1 (n = {{vault_text_n}}, descriptif) | {{vault_m1t_minus_m1}} | 0 | Non concluant : {{vault_text_fail_n}} échecs seulement. |
| 7 | M3 (5 notes du Juge), AUC-PR, test (n = {{c_n_test}}) | {{c_m3_aucpr}} | M0 {{c_base}} | Les notes du Juge ne prédisent pas l'échec. |
| 8 | M4 − texte, AUC-PR | {{m4_minus_text}} | 0 | Les notes n'ajoutent rien au texte. |
| 9 | M7 − texte, AUC-PR | {{m7_minus_text}} | 0 | Le débat n'ajoute rien de démontré au texte. |
| 10 | M5 (19 facteurs) − M0, AUC-PR, test (n = {{d_n_test}}) | {{m5_minus_m0}} | 0 | Les facteurs extraits portent un signal réel, faible. |
| 11 | M6 (texte + facteurs) − M1-texte, AUC-PR | {{m6_minus_text}} | 0 | Ce signal est déjà dans le texte complet. |
| 12 | Portefeuille figé (Σ p × coût), 25 % du budget : projets réussis | {{pf25}} | hasard {{pf25_random}} ({{pf25_p}}) | La sélection sous budget bat le hasard. |
| 13 | Contrôle M0 (taille seule), 25 % du budget | {{pf25_m0}} | hasard {{pf25_random}} ({{pf25_m0_p}}) | Le gain vient des probabilités, pas de la taille. |
| 14 | Frontière α, test : projets réussis α = 1 / 0,5 / 0 | {{frt_1_0}} / {{frt_0_5}} / {{frt_0_0}} | hasard {{frt_random}} | Pas de coût en réussite mesurable au test. |
| 15 | Frontière α, test : note d'impact α = 1 → 0 | {{frt_1_0_impact}} → {{frt_0_0_impact}} | hasard {{frt_random_impact}} | Le portefeuille suit mieux le comité (vrai par construction). |
| 16 | Comité : projets notés, erreurs, temps médian | {{com_judged}}, {{com_errors}}, {{com_seconds}} | — | Le comité fonctionne à l'échelle, à coût nul. |
| 17 | Citations retrouvées mot pour mot | {{com_quotes}} ({{com_quotes_pct}}) | — | Les arguments sont sourcés et vérifiables. |
| 18 | Test de reconnaissance : reconnu ; note IEG proposée | {{rec_recognized}} ; {{rec_rating}} | — | Pas de mémorisation détectée. |
| 19 | Extracteurs : dossiers, erreurs, citations valides | {{d_full_n}}, {{d_full_err}}, {{d_full_cit}} | pilote {{d_pilot_cit}} | L'extraction tient à l'échelle. |
| 20 | Backtest bloc D, 25 % du budget : M6 / M1-texte | {{bt_m6}} ({{bt_m6_p}}) / {{bt_text}} ({{bt_text_p}}) | hasard {{bt_random}} | À ne pas interpréter : instabilité de ± 5 points (limite 3). |

**AUC-ROC au test, IC à 95 %** (0,5 = hasard, quel que soit le taux d'échec). Chaque modèle est
mesuré sur son propre échantillon de test : on compare d'abord à 0,5, puis au texte seul sur le
même échantillon.

| Modèle | Échantillon de test | AUC-ROC [IC 95 %] | IC entièrement au-dessus de 0,5 ? |
| --- | --- | --- | --- |
| M0 · taux de base | test complet (n = {{n_test}}) | {{roc_m0}} | — (hasard par construction) |
| M1 · gradient boosting | test complet (n = {{n_test}}) | {{roc_m1}} | {{roc_m1_above}} |
| M1 · gradient boosting | projets avec texte (n = {{n_test_text}}) | {{roc_m1_text_subset}} | {{roc_m1_text_subset_above}} |
| M1-texte · TF-IDF | projets avec texte (n = {{n_test_text}}) | {{roc_m1t}} | {{roc_m1t_above}} |
| Texte seul (référence du comité) | test du comité (n = {{c_n_test}}) | {{roc_c_texte}} | {{roc_c_texte_above}} |
| M3 · 5 notes du Juge | test du comité (n = {{c_n_test}}) | {{roc_m3}} | {{roc_m3_above}} |
| M4 · texte + notes | test du comité (n = {{c_n_test}}) | {{roc_m4}} | {{roc_m4_above}} |
| M7 · texte + débat | test du comité (n = {{c_n_test}}) | {{roc_m7}} | {{roc_m7_above}} |
| Texte seul (référence du bloc D) | test du bloc D (n = {{d_n_test}}) | {{roc_d_texte}} | {{roc_d_texte_above}} |
| M5 · 19 facteurs | test du bloc D (n = {{d_n_test}}) | {{roc_m5}} | {{roc_m5_above}} |
| M6 · texte + facteurs | test du bloc D (n = {{d_n_test}}) | {{roc_m6}} | {{roc_m6_above}} |
| M1 · coffre-fort | projets évalués en 2025+ (n = {{vault_n}}) | {{roc_vault_m1}} | {{roc_vault_m1_above}} |

*Lecture : les AUC-ROC restent modestes (au mieux {{roc_max}}). M3 est sous 0,5 et son IC
contient 0,5 : les notes du Juge ne classent pas mieux que le hasard. Le texte seul du comité a un
IC qui touche 0,5, faute de projets ({{c_n_test}}). Sur le coffre-fort, M1 tombe à 0,5. Ce tableau ne dit
pas si un modèle bat un autre : pour cela, voir les écarts appariés.*

@@fig:auc@@

*Ce qu'il faut retenir : tous les modèles sont proches de leur taux de base ; seul le texte du
dossier (M1-texte, et M6 qui le contient) s'en écarte nettement, et M1 retombe au taux de base sur
le coffre-fort.*

@@fig:ecarts@@

*Ce qu'il faut retenir : trois apports sont démontrés (M1 − M0, M1-texte − M1, M5 − M0) ; aucun
apport des agents *en plus du texte* ne l'est (M4, M6 et M7 ont un intervalle qui contient zéro).*

## 13. Discussion : ce que les agents apportent / n'apportent pas

> **En simple.** Les agents ne rendent pas la prédiction meilleure, mais ils rendent chaque décision
> explicable, vérifiable et discutable.

**En technique.**

| Partie | Ce que les agents apportent | Ce qu'ils n'apportent pas |
| --- | --- | --- |
| Évaluation | Des facteurs de risque lisibles, sourcés, au signal réel (M5 − M0 = {{m5_minus_m0}}). | Aucune information prédictive en plus du texte complet (M4, M6, M7 : IC contenant 0). Les notes du Juge ne prédisent pas l'échec. |
| Multicritère | Un profil sur 5 critères que le ML n'a pas ; une frontière α pour arbitrer. | Ces notes ne sont pas validées par l'issue IEG. |
| Sélection | Avec α < 1, des portefeuilles mieux notés sur les critères. | Aucun gain de réussite démontré. |
| Agentique | Des arguments Pour / Contre sourcés ({{com_quotes_pct}} de citations exactes), un critique, des facteurs vérifiés, un test de reconnaissance négatif. | Pas de vérification de la justesse de chaque argument au-delà de la citation. |

## 14. Discussion : limites

> **En simple.** Le signal est faible, certaines vérifications n'ont pu être faites qu'une fois ou
> sur peu de projets, et quelques choix techniques ont des défauts connus. Les voici tous.

**En technique.**

1. **Signal faible.** Les meilleurs modèles restent proches du taux de base ; les AUC-ROC sont
   autour de 0,6. Le ML ne « prédit » pas l'échec d'un projet donné : il le classe un peu mieux que
   le hasard en moyenne.
2. **Test consulté en phase 2.** Le test 2012–2017 a été regardé pendant la mise au point de M1 :
   le retrait de la variable « pays » a été décidé après avoir vu le test. M1 et M1-texte ont
   ensuite été figés et le test n'a plus servi à aucun choix. Le coffre-fort, lui, n'a jamais été
   regardé avant la fin : il montre que les chiffres de test de M1 étaient optimistes.
3. **Instabilité du backtest (± 5 points selon le pool).** Même modèle (M1-texte), même objectif,
   même budget : {{pf25_share}} au bloc B, {{bt_text}} au bloc D ; seule différence : le retrait
   de {{bt_pool_gap}} projets sans date d'approbation connue. Les écarts de backtest de l'ordre de
   5 points entre deux modèles ne doivent pas être interprétés ; seule la comparaison au hasard sur
   le même pool est fiable.
4. **Coffre-fort incomplet.** Le serveur de documents a refusé les téléchargements (403) : M1-texte
   n'a été mesuré que sur {{vault_text_n}} projets ({{vault_text_fail_n}} échecs), de façon
   descriptive (protocole amendé et commité avant lecture). Les agents n'ont pas été évalués sur le
   coffre-fort.
5. **Masquage des sigles.** Le masquage laisse les sigles et certaines variantes du nom du projet,
   et environ une grande ville par document. Le test de reconnaissance est négatif, mais le
   masquage n'est pas parfait.
6. **Un seul passage du LLM.** Un modèle 7B quantifié, un passage, un tour de raffinement :
   stabilité sur plusieurs passages, ablations et prompt unique (M2) non faits, faute de quota
   gratuit. Le test du comité ({{c_n_test}} projets) a servi deux fois (M3/M4, puis M7).
7. **Bloc D.** Exactitude des facteurs mesurée sur le pilote seulement ; pas de facteurs pour
   l'entraînement ≤ 2007 : M5/M6 sont appris sur {{d_n_valid}} projets.
8. **Indicateurs pays.** Les WDI sont les valeurs révisées actuelles, pas celles connues à l'époque.
9. **Citations exactes, débat parfois creux.** Dans {{ident_cit_pct}} des paires
   ({{ident_cit_n}} sur {{ident_cit_total}}), l'avocat Pour et l'avocat Contre citent exactement
   les mêmes phrases. Une citation vérifiée prouve que la phrase existe, pas que l'argument est
   pertinent.
10. **Information géographique résiduelle.** Retirer les noms de pays et adjectifs ne retire pas
    les capitales, régions, institutions ni monnaies (section 10) : le bloc E montre que le modèle
    ne dépend pas des noms de pays, pas qu'il ignore le pays.
11. **Variables de secteur et variables non utilisées.** Le secteur manque pour
    {{sec_missing_old}} des {{sec_n_old}} projets approuvés avant 1996 ({{sec_missing_new}}
    ensuite) : pour le modèle, « secteur manquant » veut surtout dire « projet ancien » ; ce n'est
    pas corrigé (importance du secteur dans M1 : nulle). Pas de rupture de nomenclature en 2014 :
    l'IEG utilise les libellés actuels pour toutes les années ({{sec_labels_before}} libellés en
    2009–2013, {{sec_labels_after}} en 2014–2017, seuls des secteurs très rares diffèrent ; plus
    grand changement de part d'un secteur entre 2013 et 2014 : {{sec_max_jump}}) ; ce reclassement
    rétroactif n'est pas documenté. Variables disponibles mais non utilisées dans M1 : la
    catégorie environnementale et les secteurs de l'API Projects ({{api_unused_fields}}, vérifié
    sur le projet {{api_project}}), qui pourraient avoir été modifiés après l'approbation ; la
    durée de préparation n'est pas calculable (date de début dans l'API : {{api_prep_date}}).
    Les indicateurs WGI ont été testés puis écartés : ils manquent pour {{wgi_missing_train}} des
    projets d'entraînement.
12. **Portefeuilles ex aequo à α = 0.** Avec le seul jugement du comité (notes entières),
    plusieurs portefeuilles ont exactement la même valeur optimale ; le solveur en choisit un, et
    ce choix peut changer selon la plateforme (calcul figé sous Windows ; sous Linux, un projet de
    plus a été observé à α = 0). Pour les autres α de la frontière (1 ; 0,75 ; 0,5 ; 0,25), la
    solution est unique (vérifié) et identique partout.

## 15. Reproductibilité

> **En simple.** Tout le projet se relance avec quelques commandes ; les résultats de chaque étape
> sont dans le dépôt.

**En technique.** Python 3.12, `uv`. Chaque étape écrit ses résultats dans `experiments/` et son
rapport dans `reports/`.

**En ligne.** Démo : <https://investagents.streamlit.app> · vitrine : <https://frikaya12.github.io/investagents/> ·
code : <https://github.com/frikaya12/investagents>.

```bash
uv sync                                                    # installer
uv run pytest && uv run ruff check .                       # tests (hors réseau) et lint
uv run python -m investagents.data.ieg                     # notes IEG
uv run python -m investagents.data.projects_api            # dates d'approbation
uv run python -m investagents.data.amounts                 # montants à l'approbation
uv run python -m investagents.data.country_indicators      # indicateurs pays
uv run python -m investagents.data.corpus                  # textes des dossiers (long)
uv run python -m investagents.ml.run_phase2 --stage select      # M1, M1-texte (validation)
uv run python -m investagents.ml.run_phase2 --stage evaluate    # test, une fois
uv run python -m investagents.ml.run_blocB --stage select|evaluate
uv run python -m investagents.selection.choose_objective --stage select|evaluate|control
uv run python -m investagents.committee_run.build_dataset  # comité : jeu pour Kaggle
uv run python -m investagents.committee_run.analyze        # après le passage Kaggle
uv run python -m investagents.ml.run_blocC_models --stage select|evaluate   # M3 / M4
uv run python -m investagents.ml.run_m7 --stage select|evaluate
uv run python -m investagents.selection.frontier --stage valid|test
uv run python -m investagents.extract.build_dataset        # extracteurs : jeu pour Kaggle
uv run python -m investagents.extract.analyze --run experiments/blocD/kaggle_full1
uv run python -m investagents.ml.run_m6 --stage choices|select|evaluate
uv run python -m investagents.ml.run_vault --stage evaluate
uv run python -m investagents.ml.country_terms             # bloc E : liste des pays
uv run python -m investagents.ml.run_blocE --stage evaluate  # bloc E : une seule fois
uv run python -m investagents.report.build                 # ce rapport (md, html, pdf)
uv run streamlit run src/investagents/app/streamlit_app.py # démo en local
```

Les passages LLM tournent sur Kaggle (GPU T4 gratuits) : voir `kaggle/blocC/` et `kaggle/blocD/`.

## 16. Attributions et usage de l'IA

> **En simple.** Nous avons utilisé des données publiques, un projet open source et des modèles
> d'IA ; chacun est cité avec sa licence.

**En technique.**

- **Données** : notes IEG, relevés IDA/IBRD, WDI — © Banque mondiale, licence CC BY 4.0 (World Bank
  Projects API, Documents & Reports API, Indicators API).
- **mledoze/countries** (licence ODbL) : liste standard des noms de pays et adjectifs (bloc E).
- **GeoNames** (via geonamescache) : CC BY 4.0, pour le masquage des lieux.
- **DIALECTIC** (github.com/pantageepapa/DIALECTIC), licence MIT : structure du débat et prompts
  adaptés, avec attribution dans `src/investagents/debate/`.
- **Qwen2.5-7B-Instruct** (Alibaba, licence Apache 2.0), exécuté avec Ollama sur les GPU gratuits de
  Kaggle : c'est le LLM des agents.
- **Claude Code** (Anthropic) : assistant de programmation pour écrire le code, les tests et les
  rapports ; chaque étape a été relue et validée par Aya, et chaque chiffre vient de l'exécution du
  code.
- Code du projet : licence MIT.

## 17. Références

*Chaque référence a été vérifiée le 28 novembre 2026 sur la page arXiv, la page de l'éditeur ou le
registre officiel des DOI (Crossref). Les références 12 et 21 ont été vérifiées par Aya ; la 12
est confirmée par Lin, Lin & Weng (2007), Machine Learning 68, 267–276,
DOI 10.1007/s10994-007-5018-6.*

1. Irving, G., Christiano, P., Amodei, D. (2018). *AI safety via debate*. arXiv:1805.00899.
2. Du, Y., Li, S., Torralba, A., Tenenbaum, J. B., Mordatch, I. (2023). *Improving Factuality and
   Reasoning in Language Models through Multiagent Debate*. arXiv:2305.14325.
3. Liang, T. et al. (2024). *Encouraging Divergent Thinking in Large Language Models through
   Multi-Agent Debate*. EMNLP 2024 (conférence principale). arXiv:2305.19118.
4. Zheng, L. et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*. NeurIPS
   2023, Datasets and Benchmarks Track. arXiv:2306.05685.
5. Wang, L. et al. (2024). *A survey on large language model based autonomous agents*. Frontiers
   of Computer Science, 18(6), 186345. DOI 10.1007/s11704-024-40231-1.
6. DIALECTIC, *Agent pipeline for the startup evaluation* (dépôt GitHub, licence MIT) :
   github.com/pantageepapa/DIALECTIC.
7. Sparck Jones, K. (1972). *A statistical interpretation of term specificity and its application
   in retrieval*. Journal of Documentation, 28(1), 11–21. DOI 10.1108/eb026526.
8. Salton, G., Buckley, C. (1988). *Term-weighting approaches in automatic text retrieval*.
   Information Processing & Management, 24(5), 513–523. DOI 10.1016/0306-4573(88)90021-0.
9. Hastie, T., Tibshirani, R., Friedman, J. (2009). *The Elements of Statistical Learning*.
   Springer Series in Statistics, Springer New York. DOI 10.1007/978-0-387-84858-7.
10. Friedman, J. H. (2001). *Greedy function approximation: A gradient boosting machine*. The
    Annals of Statistics, 29(5), 1189–1232. DOI 10.1214/aos/1013203451.
11. Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., Liu, T.-Y. (2017).
    *LightGBM: A Highly Efficient Gradient Boosting Decision Tree*. Advances in Neural Information
    Processing Systems 30 (NIPS 2017).
12. Platt, J. C. (2000). *Probabilistic outputs for support vector machines and comparisons to
    regularized likelihood methods*. In A. J. Smola, P. Bartlett, B. Schölkopf & D. Schuurmans
    (Eds.), *Advances in Large Margin Classifiers* (pp. 61–74). Cambridge, MA : MIT Press.
13. Niculescu-Mizil, A., Caruana, R. (2005). *Predicting good probabilities with supervised
    learning*. Proceedings of the 22nd International Conference on Machine Learning (ICML 2005),
    625–632. DOI 10.1145/1102351.1102430.
14. Guo, C., Pleiss, G., Sun, Y., Weinberger, K. Q. (2017). *On Calibration of Modern Neural
    Networks*. Proceedings of the 34th International Conference on Machine Learning, PMLR 70,
    1321–1330. arXiv:1706.04599.
15. Fawcett, T. (2006). *An introduction to ROC analysis*. Pattern Recognition Letters, 27(8),
    861–874. DOI 10.1016/j.patrec.2005.10.010.
16. Davis, J., Goadrich, M. (2006). *The relationship between Precision-Recall and ROC curves*.
    Proceedings of the 23rd International Conference on Machine Learning (ICML 2006), 233–240.
    DOI 10.1145/1143844.1143874.
17. Saito, T., Rehmsmeier, M. (2015). *The Precision-Recall Plot Is More Informative than the ROC
    Plot When Evaluating Binary Classifiers on Imbalanced Datasets*. PLoS ONE, 10(3), e0118432.
    DOI 10.1371/journal.pone.0118432.
18. Efron, B., Tibshirani, R. J. (1994). *An Introduction to the Bootstrap*. Chapman and Hall/CRC.
    DOI 10.1201/9780429246593.
19. Kellerer, H., Pferschy, U., Pisinger, D. (2004). *Knapsack Problems*. Springer Berlin
    Heidelberg. DOI 10.1007/978-3-540-24777-7.
20. Google OR-Tools, *CP-SAT Solver* (documentation officielle) :
    developers.google.com/optimization/cp/cp_solver, consultée le 28 novembre 2026.
21. OECD DAC Network on Development Evaluation (2019). *Better Criteria for Better Evaluation:
    Revised Evaluation Criteria Definitions and Principles for Use*. Paris : OECD Publishing.
    oecd.org/en/publications/better-criteria-for-better-evaluation_15a9c26b-en.html (document
    DCD/DAC(2019)58/FINAL, adopté le 10 décembre 2019).

Données : World Bank Independent Evaluation Group, *Project Performance Ratings* (CC BY 4.0) ;
World Bank Projects API et Documents & Reports API ; relevés de prêts IDA et IBRD (Banque
mondiale, CC BY 4.0) ; World Development Indicators (CC BY 4.0) ; GeoNames (CC BY 4.0) ;
mledoze/countries (ODbL 1.0). Modèle : Qwen2.5-7B-Instruct (Apache 2.0).

## 18. Glossaire

@@glossary@@
