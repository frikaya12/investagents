# Commentaire parlé de la vidéo de démo

Lu par `report/demo_video.py`. Une section par page de l'appli (`## page : slug`), une ligne
`> [cible] phrase` par phrase dite. La cible est la zone montrée et surlignée pendant la phrase
(voir `TARGETS` dans demo_video.py). `{{clé}}` : chiffre lu dans les résultats (metrics.py).
`[[nom]]` : chiffre lu à l'écran pendant le passage de préchauffage, juste avant l'enregistrement.

## Introduction : accueil

> [hero] Des agents d'IA savent-ils choisir les projets à financer ?
> [label] InvestAgents l'a testé sur {{n_exploitable}} vrais projets de la Banque mondiale, dont on connaît l'issue.

## Accueil : accueil

> [bigs] L'accueil donne la réponse en trois chiffres : le texte du dossier, les notes du comité, et le portefeuille.
> [big1] Comment lire : comparez chaque chiffre au hasard, écrit juste en dessous.
> [big1] Le texte obtient une AUC-PR de {{site_m1t_aucpr_v}}, contre {{base_test_text}} pour le hasard.
> [big2] Les notes du comité font {{site_c_m3_aucpr_v}}, contre {{c_base}}.
> [bigs] À retenir : le texte prédit un peu ; les notes du comité, non.

## Fiche projet : fiche

> [replay] La fiche rejoue le débat enregistré des agents, sur un vrai projet de la période de validation.
> [pro] D'abord, l'avocat Pour défend le projet. Chaque argument cite une phrase du dossier.
> [contra] Puis l'avocat Contre cherche les faiblesses, avec la même règle.
> [judge] Ensuite, le juge donne cinq notes sur dix.
> [stamp] Ce tampon compte les citations retrouvées mot pour mot par Python : ici, [[stamp]].
> [out] Enfin, l'issue réelle, selon l'IEG : [[issue]]. Le juge donnait [[juge]] sur 10, le machine learning [[ml]] de chances de réussite.
> [out] Attention : un seul projet ne prouve rien.

## Résultats : resultats

> [dots] Les résultats comparent tous les modèles, sur des projets jamais vus.
> [dots] Comment lire : le trait pointillé est le hasard ; un point plein, en ambre, est nettement au-dessus.
> [dots] Seuls les modèles qui lisent le texte se détachent. Les notes du juge restent au hasard.
> [vault] Sur le coffre-fort, {{vault_n}} projets neufs, l'AUC-ROC des variables chiffrées passe de {{site_roc_m1_v}} à {{site_roc_vault_m1_v}}. Or 0,5, c'est le hasard.

## Décision multicritère : decision

> [kpis] Ici, on choisit les projets sous un budget limité. En haut, les indicateurs du portefeuille ; en dessous, une carte par projet.
> [slider] Le curseur alpha règle le poids entre le machine learning et le comité.
> [@slider] Je donne plus de poids au comité.
> [grid] [[entrent]] projets entrent, en ambre, et [[sortent]] sortent.
> [kpis] La note d'impact passe de [[impact_avant]] à [[impact_apres]], mais la réussite attendue baisse, de [[reussite_avant]] à [[reussite_apres]].
> [fragile] Sur les projets de test, le machine learning choisit {{pf25_share}} de projets réussis, contre {{pf25_random}} au hasard. Mais sur un groupe voisin de projets, avec {{bt_pool_gap}} projets de moins, il descend à {{bt_text}}.
> [fragile] À retenir : c'est une aide à la décision. Le choix du poids revient au décideur.

## Les agents : agents

> [judges] Deux familles d'agents : les juges, qui débattent et notent, et les extracteurs, qui relèvent dix-neuf facteurs de risque.
> [quotes] Comment lire : les citations mesurent la fiabilité ; l'AUC-PR mesure la prédiction.
> [quotes] {{com_quotes_pct}} des citations sont exactes, mais les notes font {{site_c_m3_aucpr_v}} en AUC-PR : le niveau du hasard.
> [memory] Et aucun projet n'a été reconnu de mémoire : {{rec_recognized}}.

## Limites et honnêteté : limites

> [limits] La dernière page liste les limites : chaque carte est une raison de rester prudent.
> [texts] Par exemple, sur les {{vault_n}} projets du coffre-fort, seuls {{vault_text_n}} textes ont pu être téléchargés.
> [limits] À retenir : des résultats honnêtes, mais modestes.

## Conclusion : accueil

> [hero] Le machine learning prédit faiblement.
> [qa] Les agents ne prédisent pas mieux que le texte, mais ils expliquent chaque décision avec des citations vérifiées.
> [big3] Les limites sont réelles : un signal faible, un coffre-fort qui passe de {{site_roc_m1_v}} à {{site_roc_vault_m1_v}}, et un portefeuille fragile, {{pf25_share}} ou {{bt_text}} selon le groupe de projets.
