"""Page Accueil : un hero plein écran (la question, la réponse honnête, trois grands chiffres),
puis le parcours de la démo en 5 étapes cliquables.

Chaque chiffre vient de report/metrics.py (les JSON de résultats) ; le hasard est toujours celui
de l'échantillon du chiffre. Aucune valeur p.
"""

import streamlit as st

from investagents.app import data, ui
from investagents.report.metrics import num

m = data.metrics()
r = m.raw
t = {k: ui.thin(v) for k, v in m.txt.items()}

with st.container(key="ia-pagetitle"):  # titre de page masqué (le hero le remplace)
    st.title("Accueil", anchor=False)

st.markdown(
    f"""
<section class="ia-hero">
  <div class="ia-label">Projet de machine learning · sujet n°10 · {t['n_exploitable']} projets réels</div>
  <h1>Des agents d'IA savent-ils <em>choisir</em> les projets à financer&nbsp;?</h1>
  <div class="ia-qa">
    <div><div class="ia-label">La question</div>
      <p>La Banque mondiale finance des milliers de projets&nbsp;; {t['fail_census']} échouent selon
      l'évaluation indépendante faite à la fin. Un comité d'agents d'IA qui lit le dossier écrit
      <strong>avant</strong> le financement les classe-t-il mieux qu'un modèle de machine learning&nbsp;?</p></div>
    <div><div class="ia-label">La réponse</div>
      <p><strong>Non pour prédire.</strong> Les notes du comité ne repèrent pas les échecs.
      <strong>Oui pour expliquer&nbsp;:</strong> chaque note s'appuie sur des phrases du dossier,
      vérifiées mot pour mot par Python ({t['com_quotes_pct']}).</p></div>
  </div>
  <div class="ia-bigs">
    <div class="ia-big"><div class="n">{ui.thin(num(r['m1t_aucpr']['value']))}</div>
      <div class="t">Le texte du dossier repère un peu les échecs</div>
      <div class="s">AUC-PR du modèle texte au test · hasard sur ces projets&nbsp;: <span class="ia-mono">{t['base_test_text']}</span></div></div>
    <div class="ia-big neg"><div class="n">{num(r['c_m3_aucpr']['value'])}</div>
      <div class="t">Les notes du comité, non</div>
      <div class="s">AUC-PR des 5 notes du Juge · hasard sur ces projets&nbsp;: <span class="ia-mono">{t['c_base']}</span></div></div>
    <div class="ia-big"><div class="n">{t['pf25_share'].replace(chr(0x202F) + '%', '<span class="pct">%</span>')}</div>
      <div class="t">de projets réussis dans le portefeuille choisi</div>
      <div class="s">hasard (même pool)&nbsp;: <span class="ia-mono">{t['pf25_random']}</span> ·
      <strong>Fragile&nbsp;:</strong> {t['bt_text']} sur un pool voisin ({t['bt_pool_gap']} projets de moins)</div></div>
  </div>
</section>
""",
    unsafe_allow_html=True,
)

st.markdown('<div class="ia-label">Le parcours de la démo</div>', unsafe_allow_html=True)
st.subheader("Cinq étapes, dans l'ordre de la soutenance", anchor=False)
STEPS = [
    ("views/fiche.py", "1 · Un vrai dossier", "Rejouez le débat des agents, puis révélez l'issue réelle."),
    ("views/fonctionnement.py", "2 · Comment ça marche", "Anti-fuite, machine learning, agents, sélection."),
    ("views/resultats.py", "3 · Les résultats", "Chaque modèle face au hasard de son échantillon."),
    ("views/decision.py", "4 · Décider sous budget", "Le curseur α entre machine learning et comité."),
    ("views/limites.py", "5 · Les limites", "Le coffre-fort, le backtest fragile, le masquage."),
]  # fmt: skip
with st.container(key="ia-steps"):
    cols = st.columns(5)
    for col, (page, label, desc) in zip(cols, STEPS, strict=True):
        col.page_link(page, label=label)
        col.caption(desc)

st.markdown(
    '<div class="ia-message">Le machine learning prédit faiblement&nbsp;; les agents justifient '
    "chaque décision avec des sources vérifiées, mais n'ajoutent rien au texte complet pour "
    "prédire.</div>",
    unsafe_allow_html=True,
)

with st.expander("Résumé de présentation : chaque étape, sa métrique et ce qu'elle veut dire"):
    st.markdown(data.resume_prof())
