"""Démo InvestAgents — point d'entrée Streamlit (navigation multipage).

Histoire guidée : Accueil → Fiche projet → Résultats, puis Comment ça marche, Décision
multicritère, Les agents, Limites, Glossaire (une page = un fichier de views/).

Mode présentation (bouton dans la barre latérale) : menus masqués, texte agrandi, et une barre
« page précédente / suivante / quitter » en haut de chaque page, pour projeter devant le jury.

Lancer : `uv run streamlit run src/investagents/app/streamlit_app.py`
Lit uniquement des résultats déjà calculés (experiments/, via report/metrics.py) : aucun appel
à un LLM, aucune clé d'API, aucun calcul de modèle.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "src") not in sys.path:  # Streamlit Cloud : le paquet n'est pas installé
    sys.path.insert(0, str(ROOT / "src"))

from investagents.app import ui  # noqa: E402

REPORT_URL = "https://frikaya12.github.io/investagents/rapport.html"
REPO_URL = "https://github.com/frikaya12/investagents"

st.set_page_config(page_title="InvestAgents — démo", page_icon=":material/insights:",
                   layout="wide")  # fmt: skip
ui.setup()

pages = {
    "L'histoire": [
        st.Page("views/accueil.py", title="Accueil", icon=":material/home:", default=True),
        st.Page("views/fiche.py", title="Fiche projet", icon=":material/description:"),
        st.Page("views/resultats.py", title="Résultats", icon=":material/bar_chart:"),
    ],
    "Pour aller plus loin": [
        st.Page("views/fonctionnement.py", title="Comment ça marche",
                icon=":material/account_tree:"),
        st.Page("views/decision.py", title="Décision multicritère", icon=":material/tune:"),
        st.Page("views/agents.py", title="Les agents", icon=":material/forum:"),
        st.Page("views/limites.py", title="Limites et honnêteté", icon=":material/balance:"),
        st.Page("views/glossaire.py", title="Glossaire", icon=":material/menu_book:"),
    ],
}
nav = st.navigation(pages)
order = [p for group in pages.values() for p in group]


def _set_presentation(on: bool) -> None:
    st.session_state.presentation = on


if ui.presentation_mode():
    i = next(k for k, p in enumerate(order) if p.title == nav.title)
    c1, c2, c3, c4 = st.columns([1, 1, 4, 1], vertical_alignment="center")
    if c1.button("◀ Précédente", disabled=i == 0, width="stretch"):
        st.switch_page(order[i - 1])
    if c2.button("Suivante ▶", disabled=i == len(order) - 1, width="stretch"):
        st.switch_page(order[i + 1])
    c3.markdown(f'<span class="ia-label">{i + 1} / {len(order)} · {nav.title}</span>',
                unsafe_allow_html=True)  # fmt: skip
    c4.button("Quitter", on_click=_set_presentation, args=(False,), width="stretch")
else:
    with st.sidebar:
        st.button("Mode présentation", icon=":material/slideshow:", on_click=_set_presentation,
                  args=(True,), width="stretch",
                  help="Masque les menus et agrandit le texte, pour projeter.")  # fmt: skip
        st.markdown(f"[Rapport final]({REPORT_URL}) · [Code]({REPO_URL})")
        st.caption("Projets Banque mondiale ; données IEG © Banque mondiale, CC BY 4.0. Démo "
                   "pédagogique, pas un conseil d'investissement. LLM : Qwen2.5 7B via Ollama, "
                   "0 €.")  # fmt: skip
nav.run()
