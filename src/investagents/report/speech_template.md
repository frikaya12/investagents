# Texte à dire, diapositive par diapositive

*Pour la vidéo de soutenance, à lire à voix haute avec `reports/presentation.pptx`. Chaque chiffre
est lu dans les fichiers de résultats (`report/metrics.py`). Durées estimées à @@WPM@@ mots par
minute (débit oral posé). La dernière phrase de chaque diapositive est la transition.*

@@TOTAL@@

## Diapositive 1 · Des agents d'IA savent-ils choisir les projets à financer ?

Bonjour à toutes et à tous. Je m'appelle Aya, et je vais vous présenter InvestAgents. Ma question
est simple : des agents d'IA peuvent-ils aider à choisir les projets à financer ? Pour y répondre
honnêtement, j'ai travaillé sur {{n_exploitable}} vrais projets de la Banque mondiale, dont on
connaît l'issue. Je vais vous montrer ce que les agents font bien, et ce qu'ils ne font pas. Je commence par le contexte.

## Diapositive 2 · Financer, c'est parier sur des projets dont on ne connaît pas la fin

La Banque mondiale finance des milliers de projets : des routes, des écoles, des réformes. Chaque
projet a un dossier d'évaluation, écrit avant le financement. Quand le projet est terminé, une
évaluation indépendante, l'IEG, dit s'il a réussi ou échoué. Sur ce graphique, chaque point est un
projet, placé selon son année d'approbation. Les points ambre sont les échecs : {{fail_census}}
des projets. Au moment de décider, le dossier est la seule information disponible. Mon travail consiste donc à repérer, dans ce dossier, les signes d'un futur échec. Voyons donc ce
que je cherche à savoir.

## Diapositive 3 · Un comité d'agents classe-t-il les projets mieux qu'un modèle classique ?

Ma question de recherche est la suivante : un comité d'agents d'IA, qui lit le dossier et débat,
classe-t-il les projets mieux qu'un modèle de machine learning classique ? Et ses notes
apportent-elles une information en plus ? La vérité terrain est la note de l'IEG, satisfaisant ou
non satisfaisant. J'ai trois objectifs : évaluer le risque de chaque projet avant son approbation,
choisir un portefeuille sous budget sur plusieurs critères, et expliquer chaque décision par des
phrases du dossier. Je compare donc plusieurs modèles sur les mêmes projets, avec la même mesure. Pour être utile, le comité doit faire mieux que le texte lu par un modèle simple. Pour cela, je m'appuie sur des outils classiques.

## Diapositive 4 · Six briques, toutes classiques et vérifiables

Le projet repose sur six briques, toutes connues et vérifiables. Les agents sont des modèles de
langage à qui l'on donne un rôle : un avocat Pour, un avocat Contre, un critique et un juge. Pour
le texte, j'utilise TF-IDF et une régression logistique ; pour les variables chiffrées, le gradient
boosting. La calibration de Platt rend les probabilités honnêtes. Je mesure la qualité avec
l'AUC-PR et l'AUC-ROC, et le bootstrap donne les intervalles de confiance. Enfin, un sac à dos
exact choisit les projets sous budget, avec des critères inspirés de l'OCDE. Aucune de ces briques n'est nouvelle : l'intérêt est de les combiner proprement. Mais tout commence
par les données.

## Diapositive 5 · Ne jamais laisser le modèle voir l'avenir

Au départ, j'ai {{n_rated}} projets notés par l'IEG. Parmi eux, {{n_exploitable}} ont un dossier
d'évaluation daté avant leur approbation : ce sont mes données. Ma règle numéro un, c'est
l'absence de fuite. Les agents ne lisent que des documents antérieurs à l'approbation, jamais le
rapport de fin de projet, et les noms sont masqués. J'ai aussi vérifié que le modèle de langage ne
reconnaît pas les projets de mémoire : {{rec_recognized}}. Chaque règle est vérifiée par un test
automatique. Les variables connues seulement après le projet, comme la qualité de la supervision, sont bloquées par une garde dans le code. Reste à découper ces données dans le temps.

## Diapositive 6 · Apprendre sur le passé, tester sur l'avenir

J'apprends sur le passé et je teste sur l'avenir, comme dans la vraie vie. L'entraînement va
jusqu'en 2007, avec {{n_train}} projets. La validation, de 2008 à 2011, avec {{n_valid}}
projets, sert à tous les réglages. Le test, de 2012 à 2017, avec {{n_test}} projets, est mesuré
une seule fois. Et j'ai mis de côté un coffre-fort : {{vault_n}} projets évalués en 2025 ou
après, ouverts seulement à la fin. Ce découpage empêche un modèle d'apprendre sur des projets plus récents que ceux qu'il doit juger. Comme le taux d'échec change au fil des périodes, je recalibre les probabilités sur la validation, jamais sur le test. Voici maintenant les modèles de référence.

## Diapositive 7 · Le texte du dossier, lu par un modèle simple, prédit un peu

J'ai trois modèles de référence. M0 donne toujours le taux moyen d'échec : c'est le niveau du
hasard, {{m0_aucpr}} en AUC-PR. M1, un gradient boosting sur des variables chiffrées, obtient
{{site_m1_aucpr_v}}. M1-texte lit les mots du dossier et obtient {{site_m1t_aucpr_v}}, contre
{{base_test_text}} pour le hasard sur les mêmes projets. C'est le meilleur modèle du projet, mais
le signal reste faible. La calibration de Platt fait passer l'erreur de calibration de
{{ece_before}} à {{ece_after}}. Le hasard vaut la part d'échecs de chaque échantillon : c'est pour cela que je donne toujours les deux chiffres. Passons maintenant au comité d'agents.

## Diapositive 8 · Un débat contradictoire, critère par critère, vérifié par Python

Voici le comité. Pour chaque critère, un avocat Pour et un avocat Contre argumentent en citant les
phrases du dossier par leur numéro. Un critique juge leurs arguments, ils se corrigent, puis un
Juge donne cinq notes sur dix, avec une grille à exemples. Enfin, Python vérifie chaque citation : {{com_quotes_pct}} sont
retrouvées mot pour mot, soit {{com_quotes}}. Au total, {{com_judged}} projets ont été notés, sans
erreur. Le débat sert à forcer chaque agent à citer ses preuves, au lieu de donner un avis général. Le chiffre « {{rec_recognized}} » rappelle aussi qu'aucun projet n'a été reconnu de mémoire. Passons à une deuxième famille d'agents, les extracteurs.

## Diapositive 9 · 19 facteurs de risque, chacun avec sa phrase source

Les agents extracteurs répondent à 19 questions factuelles sur le dossier. Par exemple : y a-t-il
une réinstallation de populations, ou une agence d'exécution à capacité faible ? Chaque réponse
est accompagnée de la phrase qui la prouve, et {{d_full_cit}} des citations sont valides. Seuls,
ces facteurs prédisent un peu : {{site_m5_minus_m0_v}} d'AUC-PR au-dessus du hasard. Mais ajoutés
au texte complet, ils n'apportent que {{site_m6_minus_text_v}}, ce qui n'est pas mesurable. En revanche, ces facteurs sont lisibles : un analyste peut vérifier chacun en ouvrant la phrase citée. Voyons
tous les résultats ensemble.

## Diapositive 10 · Le texte prédit un peu ; les notes du comité, non

Sur ce graphique, chaque modèle est mesuré sur son propre échantillon, et le trait pointillé
indique le hasard de cet échantillon. Un point plein, en ambre, veut dire que l'intervalle de
confiance est au-dessus du hasard. Le texte du dossier se détache : {{site_m1t_aucpr_v}} contre
{{base_test_text}}. Les notes du Juge, elles, sont au niveau du hasard : {{site_c_m3_aucpr_v}}
contre {{c_base}}. Autrement dit, le comité ne repère pas les projets qui vont échouer. Chaque intervalle est obtenu par bootstrap, en rééchantillonnant les projets. Il faut
maintenant regarder plus finement ce que les agents ajoutent.

## Diapositive 11 · Ils expliquent ; ils ne prédisent pas mieux que le texte

Pour savoir si une source ajoute de l'information, je compare deux modèles sur exactement les
mêmes projets. Si l'intervalle de l'écart contient zéro, l'apport n'est pas mesurable. Ajouter
les notes du Juge au texte donne {{site_m4_minus_text_v}}, ajouter le débat donne
{{site_m7_minus_text_v}}, ajouter les facteurs donne {{site_m6_minus_text_v}} : aucun de ces
écarts n'est mesurable. Les agents n'améliorent donc pas la prédiction. Leur vrai apport, c'est
l'explication : chaque note et chaque facteur s'appuie sur des phrases vérifiées. Pour un décideur, c'est utile, car il peut lire pourquoi un projet est jugé risqué. Il restait une
dernière vérification, sur des données neuves.

## Diapositive 12 · Ouvert une seule fois, le coffre-fort fait retomber le modèle au hasard

C'est le moment de vérité. Le coffre-fort contient {{vault_n}} projets évalués en 2025 ou après, mis de côté dès le début. Sur le test, le modèle à variables chiffrées avait une AUC-ROC de
{{site_roc_m1_v}}. Sur le coffre-fort, jamais vu, il tombe à {{site_roc_vault_m1_v}}, alors que
0,5 correspond au hasard. Mes chiffres de test étaient donc optimistes, et je préfère le dire. Son intervalle de confiance contient 0,5 : je ne peux pas le distinguer du hasard. Le
modèle texte n'a pu être mesuré que sur {{vault_text_n}} projets, car le serveur a refusé les
téléchargements : ce n'est pas concluant. Venons-en à la décision sous budget.

## Diapositive 13 · Choisir sous budget avec le ML bat le hasard

Avec un budget limité, un sac à dos exact choisit les projets à financer. Avec les probabilités
du machine learning, le portefeuille compte {{pf25_share}} de projets réussis, contre
{{pf25_random}} en moyenne pour des portefeuilles tirés au hasard. Avec la seule taille des
projets, on n'obtient que {{pf25_m0}} : le gain vient bien des probabilités. Mais c'est fragile,
puisque le même modèle fait {{bt_text}} sur un pool voisin. Le curseur alpha mélange le machine
learning et les notes du comité ; en validation, passer de tout ML à tout comité change la part
de projets réussis de {{frv_success_change}}. Je ne recommande aucun alpha : c'est au décideur de
choisir. Voici maintenant les limites.

## Diapositive 14 · Ce qu'il faut savoir avant de citer ces chiffres

Je veux être claire sur les limites. Le signal est faible : la meilleure AUC-ROC est de
{{roc_max}}, ce qui permet de classer les projets, pas de prédire l'issue d'un projet précis. Le
test a été consulté une fois pendant le projet, c'est pourquoi j'ai gardé un coffre-fort. Le
backtest est instable : {{pf25_share}} sur un pool, {{bt_text}} sur un autre. Le coffre-fort est
incomplet, avec le texte mesuré sur {{vault_text_n}} projets seulement. Le masquage laisse passer
des villes et des sigles, et je n'ai fait qu'un seul passage avec un modèle de 7 milliards de
paramètres. Toutes ces limites sont écrites dans le rapport et dans l'application. Je termine par la conclusion.

## Diapositive 15 · Conclusion

Pour conclure. Le machine learning prédit faiblement : {{site_m1t_aucpr_v}} contre
{{base_test_text}} pour le hasard, et le modèle à variables chiffrées ne tient pas sur des données neuves. Les notes des agents
ne prédisent pas l'échec : {{site_c_m3_aucpr_v}} contre {{c_base}}. En revanche, les agents
justifient chaque décision avec des sources vérifiées, à {{com_quotes_pct}}. Mon résultat principal
est donc négatif pour la prédiction, et positif pour l'explication. Un résultat négatif, établi proprement, vaut mieux qu'un succès fragile. Le code, le rapport et la démo sont en ligne, pour que chacun puisse tout vérifier. Je vais maintenant vous
montrer l'application.

## Diapositive 16 · Place à la démo

Voici la démonstration de l'application, en vidéo. Vous allez voir une fiche projet, le débat des
agents rejoué avec ses citations, puis les résultats et le curseur de décision. Tous les liens
sont sur cette diapositive : la vitrine, le rapport, le code et la démo en ligne. La vidéo suit les pages de l'application dans l'ordre, en quelques minutes. Je lance la
vidéo.
