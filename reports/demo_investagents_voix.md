# Vidéo de démo commentée : texte parlé final

*Généré par `report/demo_video.py` le 2026-11-30 · voix fr-FR-DeniseNeural (edge-tts) · durée 4:44 (284.7 s).*


## 0:01 · Introduction

- `0:01` Des agents d'IA savent-ils choisir les projets à financer ?
- `0:05` InvestAgents l'a testé sur 8 260 vrais projets de la Banque mondiale, dont on connaît l'issue.

## 0:12 · Accueil

- `0:12` L'accueil donne la réponse en trois chiffres : le texte du dossier, les notes du comité, et le portefeuille.
- `0:19` Comment lire : comparez chaque chiffre au hasard, écrit juste en dessous.
- `0:25` Le texte obtient une AUC-PR de 0,297, contre 0,216 pour le hasard.
- `0:33` Les notes du comité font 0,200, contre 0,213.
- `0:40` À retenir : le texte prédit un peu ; les notes du comité, non.

## 0:55 · Fiche projet

- `0:55` La fiche rejoue le débat enregistré des agents, sur un vrai projet de la période de validation.
- `1:02` D'abord, l'avocat Pour défend le projet. Chaque argument cite une phrase du dossier.
- `1:09` Puis l'avocat Contre cherche les faiblesses, avec la même règle.
- `1:14` Ensuite, le juge donne cinq notes sur dix.
- `1:18` Ce tampon compte les citations retrouvées mot pour mot par Python : ici, 10 citations sur 10.
- `1:25` Enfin, l'issue réelle, selon l'IEG : plutôt satisfaisant. Le juge donnait 6,2 sur 10, le machine learning 85 % de chances de réussite.
- `1:37` Attention : un seul projet ne prouve rien.

## 1:45 · Résultats

- `1:45` Les résultats comparent tous les modèles, sur des projets jamais vus.
- `1:50` Comment lire : le trait pointillé est le hasard ; un point plein, en ambre, est nettement au-dessus.
- `1:57` Seuls les modèles qui lisent le texte se détachent. Les notes du juge restent au hasard.
- `2:03` Sur le coffre-fort, 700 projets neufs, l'AUC-ROC des variables chiffrées passe de 0,567 à 0,509. Or 0,5, c'est le hasard.

## 2:20 · Décision multicritère

- `2:20` Ici, on choisit les projets sous un budget limité. En haut, les indicateurs du portefeuille ; en dessous, une carte par projet.
- `2:30` Le curseur alpha règle le poids entre le machine learning et le comité.
- `2:40` Je donne plus de poids au comité.
- `2:44` 30 projets entrent, en ambre, et 26 sortent.
- `2:48` La note d'impact passe de 7,09 à 7,60, mais la réussite attendue baisse, de 84,3 % à 79,7 %.
- `2:59` Sur les projets de test, le machine learning choisit 85,3 % de projets réussis, contre 77,2 % au hasard. Mais sur un groupe voisin de projets, avec 16 projets de moins, il descend à 80,5 %.
- `3:16` À retenir : c'est une aide à la décision. Le choix du poids revient au décideur.

## 3:25 · Les agents

- `3:25` Deux familles d'agents : les juges, qui débattent et notent, et les extracteurs, qui relèvent dix-neuf facteurs de risque.
- `3:33` Comment lire : les citations mesurent la fiabilité ; l'AUC-PR mesure la prédiction.
- `3:40` 99,8 % des citations sont exactes, mais les notes font 0,200 en AUC-PR : le niveau du hasard.
- `3:49` Et aucun projet n'a été reconnu de mémoire : 0 / 50.

## 3:57 · Limites et honnêteté

- `3:57` La dernière page liste les limites : chaque carte est une raison de rester prudent.
- `4:02` Par exemple, sur les 700 projets du coffre-fort, seuls 78 textes ont pu être téléchargés.
- `4:10` À retenir : des résultats honnêtes, mais modestes.

## 4:17 · Conclusion

- `4:17` Le machine learning prédit faiblement.
- `4:21` Les agents ne prédisent pas mieux que le texte, mais ils expliquent chaque décision avec des citations vérifiées.
- `4:28` Les limites sont réelles : un signal faible, un coffre-fort qui passe de 0,567 à 0,509, et un portefeuille fragile, 85,3 % ou 80,5 % selon le groupe de projets.
