<!-- Fichier généré par `uv run python -m investagents.report.build` depuis src/investagents/report/aide_memoire_template.md : ne pas modifier à la main. -->
# InvestAgents · aide-mémoire (une page)

**La question.** Un comité d'agents d'IA qui lit le dossier écrit *avant* le financement classe-t-il
les projets de la Banque mondiale mieux qu'un modèle de machine learning ? Ses notes apportent-elles
une information en plus ?

**La réponse.** Non pour la prédiction ; oui pour l'explication. *Le machine learning prédit
faiblement ; les agents justifient chaque décision avec des sources vérifiées, mais n'ajoutent rien
au texte complet pour prédire.*

## Les 5 chiffres à connaître par cœur

| # | Chiffre | Ce qu'il veut dire |
| --- | --- | --- |
| 1 | **8 260** projets | vrais projets notés par l'IEG, avec un dossier daté avant l'approbation ; 26,8 % en échec |
| 2 | **0,297** contre 0,216 | AUC-PR du modèle texte au test, contre le hasard sur les mêmes projets : le ML prédit un peu |
| 3 | **0,200** contre 0,213 | AUC-PR des 5 notes du Juge, contre le hasard : les notes ne prédisent pas l'échec |
| 4 | **99,8 %** | citations des agents retrouvées mot pour mot par Python (0 / 50 projets reconnus de mémoire) |
| 5 | **0,567 → 0,509** | AUC-ROC du modèle à variables chiffrées, du test au coffre-fort (0,5 = hasard) : le test était optimiste |

## La méthode en 4 lignes

1. Anti-fuite : documents datés avant l'approbation, noms masqués, jamais le rapport de fin de projet.
2. Découpage temporel : entraînement ≤ 2007, validation 2008–2011, test 2012–2017, coffre-fort
   (évalués en 2025 ou après) ouvert une seule fois.
3. Comité : avocat Pour, avocat Contre, critique, raffinement, Juge (5 critères) ; citations vérifiées
   en Python. Extracteurs : 19 facteurs de risque cités.
4. Sélection : sac à dos exact sous budget (25 % par cohorte, plafond par pays) ; curseur α entre ML
   et comité, aucun α recommandé.

## À dire si on me pousse

- **Sélection** : 85,3 % de projets réussis contre 77,2 % pour le hasard (même pool) ;
  instable selon le pool (80,5 % sans 16 projets).
- **Pays** : retirer les noms de pays ne change presque rien (−0,003 [−0,011 ; 0,004]).
- **Agents + texte** : notes −0,031 [−0,088 ; 0,029], facteurs +0,003 [−0,039 ; 0,043] : rien de mesurable.

## À ne jamais dire

- « Les agents prédisent mieux. »
- « p ≤ 0,001 » ou toute valeur p : je compare au hasard sur le même échantillon, avec un intervalle.
- Un chiffre de hasard sans dire de quel échantillon il vient.
