# Script de la vidéo (environ 19 minutes)

*À lire à voix haute. Phrases courtes. Chaque chiffre est lu dans les fichiers de résultats
(`report/metrics.py`) : si un résultat change, le script change avec lui.*

**Avant d'enregistrer**

- Écran en 1920 × 1080, notifications coupées.
- Ouvrir `reports/presentation.pptx` en mode diaporama.
- Ouvrir la démo : https://investagents.streamlit.app (ou en local :
  `uv run streamlit run src/investagents/app/streamlit_app.py`), puis cliquer sur
  **« Mode présentation »** dans la barre latérale (menus masqués, texte agrandi).
- Garder la Fiche projet prête sur le premier projet de la liste.

---

## Partie 1 · Les diapositives (0:00 – 12:00)

### 0:00 – 0:40 · Diapositive 1, titre

> Bonjour. Je m'appelle Aya.
> Mon projet pose une question simple : des agents d'IA peuvent-ils aider à choisir les projets à financer ?
> J'ai travaillé sur {{n_exploitable}} vrais projets de la Banque mondiale.
> Je vais vous montrer ce que les agents font bien, et ce qu'ils ne font pas.

### 0:40 – 1:30 · Diapositive 2, contexte

> La Banque mondiale finance des milliers de projets. Des routes, des écoles, des réformes.
> Chaque projet a un dossier, écrit avant le financement.
> À la fin du projet, une évaluation indépendante, l'IEG, dit s'il a réussi.
> Ici, chaque point est un projet. En ambre, ceux qui ont échoué : {{fail_census}}.
> Choisir, c'est décider sans connaître la fin.

### 1:30 – 2:15 · Diapositive 3, problématique et objectifs

> Ma question : un comité d'agents d'IA, qui lit le dossier et débat, classe-t-il les projets mieux qu'un modèle classique ?
> Et ses notes apportent-elles une information en plus ?
> J'ai trois objectifs : évaluer chaque projet, choisir sous budget, et expliquer chaque décision.

### 2:15 – 3:15 · Diapositive 4, fondements théoriques

> Six briques, toutes classiques.
> Des agents de langage, avec des rôles, qui débattent.
> Pour le texte : TF-IDF et régression logistique.
> Pour les chiffres : le gradient boosting.
> La calibration de Platt rend les probabilités honnêtes.
> On mesure avec l'AUC-PR et l'AUC-ROC, et le bootstrap donne l'incertitude.
> Enfin, un sac à dos exact choisit sous budget, sur des critères inspirés de l'OCDE.

### 3:15 – 4:05 · Diapositive 5, données et anti-fuite

> {{n_rated}} projets sont notés par l'IEG.
> {{n_exploitable}} ont un dossier daté avant leur approbation.
> Règle numéro un : aucune fuite.
> Les agents ne lisent que des documents antérieurs à l'approbation. Jamais le rapport de fin de projet.
> Les noms sont masqués. Et chaque règle est vérifiée par un test.

### 4:05 – 4:50 · Diapositive 6, découpage temporel et coffre-fort

> On apprend sur le passé, on teste sur l'avenir.
> Entraînement jusqu'en 2007. Validation de 2008 à 2011, pour tous les réglages. Test de 2012 à 2017.
> Et un coffre-fort : {{vault_n}} projets évalués en 2025 ou après.
> Mis de côté dès le début. Ouvert une seule fois, à la fin.

### 4:50 – 5:40 · Diapositive 7, machine learning de référence

> Trois modèles de référence.
> M0 dit toujours le taux moyen : c'est le hasard.
> M1 utilise des chiffres sur le projet et le pays : {{site_m1_aucpr_v}}, contre {{m0_aucpr}} pour le hasard.
> M1-texte lit les mots du dossier : {{site_m1t_aucpr_v}}, contre {{base_test_text}} sur les mêmes projets.
> C'est le meilleur modèle du projet. Mais le signal reste faible.

### 5:40 – 6:40 · Diapositive 8, le comité d'agents

> Voici le comité.
> Pour chaque critère, un avocat Pour et un avocat Contre argumentent.
> Ils citent les phrases du dossier par leur numéro.
> Un critique juge les arguments. Ils se corrigent. Puis un Juge donne cinq notes sur dix.
> Enfin, Python vérifie chaque citation : {{com_quotes_pct}} sont retrouvées mot pour mot.
> Et le modèle de langage n'a reconnu aucun projet de mémoire : {{rec_recognized}}.

### 6:40 – 7:20 · Diapositive 9, extraction des facteurs

> Une deuxième famille d'agents : les extracteurs.
> Ils répondent à 19 questions factuelles. Par exemple : y a-t-il une réinstallation de populations ?
> Toujours avec la phrase qui le prouve.
> Seuls, ces facteurs prédisent un peu : {{site_m5_minus_m0_v}} au-dessus du hasard.
> Ajoutés au texte : {{site_m6_minus_text_v}}. Rien de mesurable.

### 7:20 – 8:05 · Diapositive 10, résultats

> Voici tous les modèles. Chacun est mesuré sur son propre échantillon.
> Le trait pointillé, c'est le hasard de cet échantillon.
> Le texte du dossier se détache.
> Les notes du Juge, elles, sont au niveau du hasard : {{site_c_m3_aucpr_v}}, contre {{c_base}}.

### 8:05 – 8:55 · Diapositive 11, ce que les agents apportent vraiment

> Pour savoir si une source ajoute quelque chose, je compare deux modèles sur les mêmes projets.
> Si l'intervalle franchit zéro, l'apport n'est pas mesurable.
> Les notes : {{site_m4_minus_text_v}}. Le débat : {{site_m7_minus_text_v}}. Les facteurs : {{site_m6_minus_text_v}}.
> Rien de mesurable en plus du texte.
> Ce que les agents apportent vraiment, c'est l'explication.

### 8:55 – 9:40 · Diapositive 12, le coffre-fort

> Le moment de vérité.
> Sur le test, M1 avait une AUC-ROC de {{site_roc_m1_v}}.
> Sur le coffre-fort, jamais vu : {{site_roc_vault_m1_v}}. C'est le niveau du hasard.
> Nos chiffres de test étaient optimistes. Je préfère le dire.

### 9:40 – 10:35 · Diapositive 13, sélection et curseur alpha

> Décider sous budget.
> Avec les probabilités du ML, le portefeuille réussit à {{pf25_share}}.
> Des portefeuilles tirés au hasard : {{pf25_random}} en moyenne.
> Avec la seule taille des projets : {{pf25_m0}}. Le gain vient donc des probabilités.
> Attention, c'est fragile : {{bt_text}} sur un pool voisin.
> Le curseur alpha mélange le ML et le comité. Aucun alpha n'est recommandé : c'est au décideur.

### 10:35 – 11:10 · Diapositive 14, limites

> Les limites, sans les cacher.
> Le signal est faible : au mieux {{roc_max}} d'AUC-ROC.
> Le test a été consulté une fois. Le backtest est instable. Le coffre-fort est incomplet.
> Le masquage laisse des villes et des sigles. Et un seul passage d'un petit modèle de langage.

### 11:10 – 11:40 · Diapositive 15, conclusion

> Le machine learning prédit faiblement.
> Les agents justifient chaque décision avec des sources vérifiées.
> Mais ils n'ajoutent rien au texte complet pour prédire.
> Un résultat négatif, établi proprement, vaut mieux qu'un succès fragile.

### 11:40 – 12:00 · Diapositive 16, démo et liens

> Place à la démo.

*Passer à la fenêtre de la démo Streamlit, déjà en mode présentation.*

---

## Partie 2 · La démo Streamlit (12:00 – 18:10)

### 12:00 – 12:40 · Page Accueil

*À l'écran : le haut de l'accueil.*

> Voici la démo. La question, la réponse, et trois chiffres.
> Le texte : {{site_m1t_aucpr_v}}. Les notes du comité : {{site_c_m3_aucpr_v}}. Le portefeuille : {{pf25_share}}.

*Clic : **« Suivante ▶ »** en haut de l'écran.*

### 12:40 – 15:00 · Page Fiche projet

*À l'écran : la fiche du premier projet de la liste.*

> Voici un vrai projet, de la période de validation.
> Je rejoue le débat des agents. C'est un débat enregistré, pas un appel en direct.

*Clic : **« Lancer le débat »**. Laisser s'écrire deux arguments.*

> Chaque argument s'écrit. Le trait d'ambre mène à la phrase citée du dossier.

*Survoler un argument : sa phrase s'allume. Puis clic : **« tout afficher »**.*

> Voici les cinq notes du Juge.
> Et le tampon : chaque citation a été retrouvée mot pour mot par Python.

*Clic : **« Révéler l'issue réelle »**.*

> Voici ce qui s'est vraiment passé.
> Mais un seul projet ne prouve rien. Ce qui compte, c'est la mesure sur des centaines de projets.

*Faire défiler jusqu'aux facteurs de risque.*

> Et voici les facteurs de risque relevés par l'agent extracteur, chacun avec sa phrase source.

*Clic : **« Suivante ▶ »**.*

### 15:00 – 16:20 · Page Résultats

*À l'écran : le premier graphique ; attendre la fin de l'animation.*

> Chaque point part du hasard de son échantillon, puis glisse vers sa valeur.
> Le texte s'écarte du hasard. Les notes du Juge, non.

*Faire défiler jusqu'au coffre-fort.*

> Sur le coffre-fort, le modèle à variables chiffrées retombe à {{site_roc_vault_m1_v}}.

*Faire défiler jusqu'aux écarts appariés.*

> Ici, chaque écart part de zéro. Les agents n'ajoutent rien de mesurable au texte.

*Clics : **« Suivante ▶ »** deux fois, jusqu'à la page Décision multicritère.*

### 16:20 – 17:30 · Page Décision multicritère

*À l'écran : les curseurs et le portefeuille.*

> Je suis le décideur. Ce curseur, alpha, règle le poids du ML et du comité.

*Clic : déplacer le curseur **α** de 0,50 vers 0,20.*

> Le portefeuille se recompose. En ambre, les projets qui entrent. Barrés, ceux qui sortent.
> La note d'impact monte. Mais c'est attendu : on choisit justement avec ces notes.
> Et je rappelle que c'est fragile : {{bt_text}} sur un pool voisin.

*Clics : **« Suivante ▶ »** deux fois, jusqu'à la page Limites et honnêteté.*

### 17:30 – 18:10 · Page Limites et honnêteté

> Toutes les limites sont écrites ici, comme dans le rapport.
> Le coffre-fort, le backtest instable, le masquage imparfait.

---

## Partie 3 · Conclusion (18:10 – 18:40)

*Revenir à la diapositive 15, ou à l'accueil de la démo.*

> Pour résumer.
> Le texte du dossier prédit un peu. Les agents ne prédisent pas mieux.
> Mais ils expliquent chaque décision, avec des preuves vérifiables.
> Le code, le rapport et la démo sont en ligne, sur la vitrine du projet.
> Merci de votre attention.
