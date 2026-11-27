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
| 1 | **{{n_exploitable}}** projets | vrais projets notés par l'IEG, avec un dossier daté avant l'approbation ; {{fail_census}} en échec |
| 2 | **{{site_m1t_aucpr_v}}** contre {{base_test_text}} | AUC-PR du modèle texte au test, contre le hasard sur les mêmes projets : le ML prédit un peu |
| 3 | **{{site_c_m3_aucpr_v}}** contre {{c_base}} | AUC-PR des 5 notes du Juge, contre le hasard : les notes ne prédisent pas l'échec |
| 4 | **{{com_quotes_pct}}** | citations des agents retrouvées mot pour mot par Python ({{rec_recognized}} projets reconnus de mémoire) |
| 5 | **{{site_roc_m1_v}} → {{site_roc_vault_m1_v}}** | AUC-ROC du modèle à variables chiffrées, du test au coffre-fort (0,5 = hasard) : le test était optimiste |

## La méthode en 4 lignes

1. Anti-fuite : documents datés avant l'approbation, noms masqués, jamais le rapport de fin de projet.
2. Découpage temporel : entraînement ≤ 2007, validation 2008–2011, test 2012–2017, coffre-fort
   (évalués en 2025 ou après) ouvert une seule fois.
3. Comité : avocat Pour, avocat Contre, critique, raffinement, Juge (5 critères) ; citations vérifiées
   en Python. Extracteurs : 19 facteurs de risque cités.
4. Sélection : sac à dos exact sous budget (25 % par cohorte, plafond par pays) ; curseur α entre ML
   et comité, aucun α recommandé.

## À dire si on me pousse

- **Sélection** : {{pf25_share}} de projets réussis contre {{pf25_random}} pour le hasard (même pool) ;
  instable selon le pool ({{bt_text}} sans {{bt_pool_gap}} projets).
- **Pays** : retirer les noms de pays ne change presque rien ({{e_diff_aucpr}}).
- **Agents + texte** : notes {{m4_minus_text}}, facteurs {{m6_minus_text}} : rien de mesurable.

## À ne jamais dire

- « Les agents prédisent mieux. »
- « p ≤ 0,001 » ou toute valeur p : je compare au hasard sur le même échantillon, avec un intervalle.
- Un chiffre de hasard sans dire de quel échantillon il vient.
