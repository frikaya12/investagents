# Guide de la démo (15 à 20 minutes)

*Pour Aya, le jour de la soutenance. Chaque chiffre de ce guide est lu dans les fichiers de
résultats (`report/metrics.py`) : si un résultat change, le guide change avec lui.*

**Ce qu'il faut ouvrir avant de commencer**

1. La vitrine : `docs/index.html` (en ligne sur GitHub Pages, ou en double-cliquant sur le fichier :
   elle marche sans internet).
2. La démo Streamlit : <https://investagents.streamlit.app> (en local : voir le plan B). L'ouvrir quelques minutes
   avant : le premier chargement peut être long. Cliquer sur **« Mode présentation »**
   dans la barre latérale : menus masqués, texte agrandi, boutons « Précédente / Suivante » en haut.
3. Le rapport PDF `reports/rapport_final.pdf`, en réserve.

**La phrase à garder en tête du début à la fin**

> Le machine learning prédit faiblement ; les agents justifient chaque décision avec des sources
> vérifiées, mais n'ajoutent rien au texte complet pour prédire.

---

## Déroulé minuté

### 0–2 min · Le problème

*À montrer : le haut de la vitrine (titre et nuage de points).*

- « La Banque mondiale finance des milliers de projets. Une fois terminés, une évaluation
  indépendante, l'IEG, dit s'ils ont réussi. Dans nos données, {{fail_census}} des projets ont échoué. »
- « La question du sujet : un comité d'agents d'IA qui lit le dossier écrit *avant* le financement
  peut-il aider à choisir les bons projets ? Et fait-il mieux qu'un modèle de machine learning
  classique ? »
- « Chaque point est un vrai projet : {{n_exploitable}} au total. En ambre, ceux qui ont échoué. »
- Cliquer sur « Le découpage » : « On apprend sur le passé, on teste sur l'avenir. »
- Cliquer sur « Le coffre-fort » : « Ces projets-là, on les a mis sous clé dès le début et ouverts une
  seule fois, à la fin. »

### 2–5 min · Le pipeline

*À montrer : la page « Fonctionnement » de la démo, ou le schéma du rapport.*

- « Les agents ne lisent que des documents datés **avant** l'approbation du projet, avec les noms
  masqués. Jamais le rapport de fin de projet : sinon ce serait de la triche. »
- « Pour chaque critère, un avocat Pour et un avocat Contre argumentent en citant des phrases du
  dossier. Un critique relit, ils corrigent, puis un Juge donne cinq notes sur 10. »
- « Python vérifie que chaque phrase citée existe mot pour mot dans le dossier. Aucun chiffre ne
  vient du modèle de langage. »
- « À côté, des agents extracteurs relèvent 19 facteurs de risque factuels (réinstallation de
  populations, cofinanceurs, capacité de l'agence…), chacun avec sa phrase source. »
- « Enfin, un optimiseur choisit le portefeuille qui tient dans le budget. »

### 5–10 min · La fiche projet, en direct

*À montrer : la page « Fiche projet » de la démo (projets de validation), ou le replay de la vitrine.*

1. Choisir un projet. « Voici ce que dit le machine learning : une probabilité de réussite. Et voici
   les cinq notes du Juge. »
2. Cliquer sur **« Lancer le débat »**. Dire tout de suite : « C'est la relecture d'un débat
   enregistré, pas un appel en direct. » Laisser s'écrire deux ou trois arguments, puis cliquer sur
   « tout afficher » pour gagner du temps.
3. Montrer un trait d'ambre : « Chaque argument renvoie à une phrase du dossier, et Python a vérifié
   qu'elle y est (le tampon). Sur tous les projets : {{com_quotes_pct}} des citations retrouvées mot
   pour mot. »
4. Cliquer sur **« Révéler l'issue réelle »**. Quelle que soit l'issue : « Un seul projet ne prouve
   rien. Ce qui compte, c'est la mesure sur des centaines de projets. »
5. Faire défiler jusqu'aux facteurs de risque extraits (chacun avec sa phrase source).

### 10–13 min · Les résultats et leur lecture honnête

*À montrer : les trois chiffres géants puis le graphique des écarts appariés (vitrine).*

- « Le texte du dossier, lu par un modèle simple, repère un peu les échecs : {{site_m1t_aucpr_v}}, contre
  {{base_test_text}} pour le hasard sur les mêmes projets. »
- « Les notes du comité, elles, ne font pas mieux que le hasard : {{site_c_m3_aucpr_v}} contre {{c_base}}. »
- « Pour savoir si une source ajoute quelque chose, on compare deux modèles sur exactement les mêmes
  projets. Si l'intervalle franchit zéro, l'apport n'est pas mesurable. » Montrer les lignes :
  notes + texte : {{m4_minus_text}} ; facteurs + texte : {{m6_minus_text}}.
- « Les facteurs extraits, seuls, portent un vrai signal, faible : {{m5_minus_m0}}. Mais le texte
  complet contient déjà cette information. »
- À éviter : toute phrase qui laisse croire que les agents améliorent la prédiction. Pour le
  portefeuille, la formule correcte est {{pf25_p}} (aucun des 1 000 tirages au hasard ne fait mieux).

### 13–16 min · Le coffre-fort et la sélection

*À montrer : la section coffre-fort, puis la page « Décision » de la démo (ou le curseur α de la vitrine).*

- « Sur le test, le modèle à variables chiffrées avait une AUC-ROC de {{site_roc_m1_v}}. Sur le
  coffre-fort, jamais vu : {{site_roc_vault_m1_v}}. 0,5, c'est le hasard. Nos chiffres de test étaient
  optimistes, et on le dit. »
- « Pour choisir sous budget, le portefeuille du modèle texte a {{pf25_share}} de projets réussis,
  contre {{pf25_random}} en moyenne pour des portefeuilles tirés au hasard dans le même pool. Avec
  la seule taille des projets, on ne bat pas le hasard ({{pf25_m0}}) : le gain vient des probabilités. »
- Bouger le curseur α : « α règle le poids du comité. Plus on lui donne de poids, plus le
  portefeuille suit son jugement. En validation, ça coûte des projets réussis
  ({{frv_success_change}}) ; au test, l'écart est dans le bruit. Aucun α n'est recommandé : c'est au
  décideur de choisir. »

### 16–18 min · Les limites

*À montrer : la section Limites de la vitrine.*

- « Le signal est faible : meilleure AUC-ROC {{roc_max}}. »
- « Le test a été consulté une fois en phase 2. C'est pour ça que le coffre-fort existe. »
- « Le backtest est instable : {{pf25_share}} sur un pool, {{bt_text}} sur le même pool privé de
  {{bt_pool_gap}} projets. »
- « Un seul passage d'un petit modèle de langage (7B), faute de quota gratuit. »
- « Le masquage n'est pas parfait : il laisse des villes et des sigles. »
- Conclure par la phrase à garder en tête.

### 18–20 min · Questions

Voir les 12 questions ci-dessous.

---

## Les 12 questions les plus probables du jury

**1. Que vaut le hasard en AUC-PR ? Et en AUC-ROC ?**
En AUC-PR, le hasard vaut la part d'échecs de l'échantillon, donc il change d'un échantillon à
l'autre : {{base_test_text}} sur le test du modèle texte, {{c_base}} sur le test du comité,
{{vault_m0_aucpr}} sur le coffre-fort. En AUC-ROC, le hasard vaut toujours 0,5. On compare donc
chaque modèle au hasard de *son* échantillon.

**2. Pourquoi l'AUC-PR plutôt que l'exactitude (accuracy) ?**
Les échecs sont minoritaires ({{fail_test}} au test). Un modèle qui dit « tout réussit » aurait une
bonne exactitude et ne servirait à rien. L'AUC-PR mesure si l'on classe bien les projets à risque
en tête de liste.

**3. Une AUC-ROC autour de 0,6, ce n'est pas très bon ?**
Non, et on le dit : meilleure AUC-ROC au test {{roc_max}}. Les modèles classent un peu mieux que le
hasard en moyenne ; ils ne prédisent pas l'issue d'un projet donné. Prédire la réussite d'un projet
de développement à partir de son dossier initial est très difficile.

**4. Pourquoi le texte suffit-il ? Pourquoi les agents n'ajoutent-ils rien ?**
Ajouter les notes du Juge au texte : {{m4_minus_text}} ; ajouter les sorties du débat :
{{m7_minus_text}} ; ajouter les facteurs extraits : {{m6_minus_text}}. Tous ces intervalles
contiennent zéro. Les agents lisent le même dossier que le modèle texte : ils le résument, mais
n'y trouvent pas d'information que le texte complet ne contenait pas déjà.

**5. Le modèle reconnaît-il simplement le pays ?**
Les noms de pays font partie des mots les plus lourds ({{e_top100_share}} des 100 premiers). On les a
tous retirés et on a réentraîné le même modèle : AUC-PR {{e_orig_aucpr}} → {{e_nc_aucpr}}, écart
{{e_diff_aucpr}}, soit {{e_share_lost}} du gain perdu. Verdict fixé à l'avance : {{e_verdict}}.
Nuance : les capitales, institutions et monnaies restent ; le modèle ne dépend pas des *noms* de
pays, ce qui ne prouve pas qu'il ignore le pays. La variable « pays » a été retirée du modèle à
variables chiffrées.

**6. Et le secteur, qui manque pour les vieux projets ?**
Il manque pour {{sec_missing_old}} des {{sec_n_old}} projets approuvés avant 1996, et
{{sec_missing_new}} ensuite. Pour le modèle, « secteur manquant » veut surtout dire « projet ancien ».
Ce n'est pas corrigé, mais l'importance du secteur dans le modèle est nulle.

**7. Vous avez regardé le test : vos résultats ne sont-ils pas biaisés ?**
Oui, une fois, en phase 2 : le retrait de la variable « pays » a été décidé après avoir vu le test.
Ensuite, les modèles ont été figés et le test n'a plus servi à aucun choix. Surtout, le coffre-fort
n'a jamais été regardé avant la fin, et il montre justement que le test était optimiste
({{site_roc_m1_v}} → {{site_roc_vault_m1_v}} en AUC-ROC).

**8. Le backtest est-il fiable ?**
La comparaison au hasard sur un même pool, oui : {{pf25_share}} contre une moyenne de {{pf25_random}},
et 95 % des portefeuilles tirés au hasard entre {{pf25_random_band}}. Les écarts de quelques points
entre deux modèles, non : retirer {{bt_pool_gap}} projets du pool fait passer le même modèle de
{{pf25_share}} à {{bt_text}}.

**9. Un modèle de 7B, ce n'est pas trop petit ?**
C'est une limite assumée : Qwen2.5 7B en local (Ollama), sur les GPU gratuits de Kaggle, un seul
passage, coût LLM nul. Un plus gros modèle écrirait peut-être de meilleurs arguments. Mais il lirait
le même dossier, que le modèle texte exploite déjà ; on ne l'a pas testé, donc on ne peut pas
l'affirmer.

**10. Le modèle de langage ne connaît-il pas déjà ces projets ?**
On l'a testé : {{rec_recognized}} projets reconnus de mémoire, et les noms sont masqués. Le masquage
n'est pas parfait (villes, sigles), mais rien n'indique que le modèle se souvienne de l'issue.

**11. Une citation vérifiée garantit-elle un bon argument ?**
Non. Elle prouve que la phrase existe, pas que l'argument est pertinent. Dans {{ident_cit_pct}} des
cas ({{ident_cit_n}} sur {{ident_cit_total}}), les avocats Pour et Contre citent exactement les mêmes
phrases.

**12. Pourquoi pas de comparaison avec un prompt unique, ni d'ablations ?**
Faute de quota gratuit : le comité a tourné une fois ({{com_hours}} sur Kaggle). Le prompt unique
(M2), la stabilité sur plusieurs passages et les ablations sont dans les limites, comme travail à
faire.

---

## Plan B (si internet ou la démo tombe)

1. **Démo en local** (sans internet, une fois les dépendances installées) :
   ```bash
   uv sync
   uv run streamlit run src/investagents/app/streamlit_app.py
   ```
   La démo lit des résultats déjà calculés (`experiments/`) ; elle n'appelle aucun modèle de langage.
2. **Vitrine hors ligne** : ouvrir `docs/index.html` dans le navigateur. Elle ne charge aucune
   ressource externe ; le replay du débat y fonctionne.
3. **Captures de secours** : `docs/captures/` (une par page de la démo, plus la vitrine et le replay).
4. **Rapport PDF** : `reports/rapport_final.pdf`, avec sommaire et glossaire.

**Avant le jour J** : lancer la démo locale une fois sur l'ordinateur de la soutenance, et garder le
PDF et les captures sur une clé USB.
