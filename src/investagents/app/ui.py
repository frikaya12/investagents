"""Éléments d'interface communs à toutes les pages de la démo.

Même direction artistique que la vitrine (docs/index.html) :
- fond encre sombre ; ambre = citations et sélection ; rouge sourd = échecs ; bleu froid = succès
  (rouge et bleu validés avec le script de palette du skill dataviz : séparation pour les
  daltonismes, contraste sur le fond) ;
- titres en serif éditorial, chiffres en police mono : polices embarquées par Streamlit
  (Source Serif / Source Code / Source Sans, licence OFL), aucune ressource externe ;
- `intro()`, `takeaway()`, `gloss()`, `card()`, `badge()`, `quote()` : briques de texte ;
- `layout()` / `show()` : gabarit Plotly sombre commun ;
- `presentation_mode()` : bouton qui masque les menus et agrandit le texte (projection).
"""

from __future__ import annotations

import re
from html import escape

import plotly.graph_objects as go
import streamlit as st

from investagents.report import glossary

# --- palette (mêmes valeurs que la vitrine et .streamlit/config.toml) ---
INK_BG, INK_BG2, RULE = "#0e0f12", "#15171b", "#2a2c31"
BONE, BONE2, BONE3 = "#ece6da", "#bdb6a8", "#8f897d"
AMBER, RED, BLUE = "#f2a33a", "#c9604f", "#5a92e6"
AMBER_DIM, RED_DIM, BLUE_DIM = "rgba(242,163,58,.16)", "rgba(201,96,79,.18)", "rgba(90,146,230,.18)"
# Noms historiques gardés pour les pages : ORANGE = échec (rouge sourd), GREEN = succès (bleu).
ORANGE, GREEN, GREY = RED, BLUE, BONE3
INK, INK2, GRID, SURFACE = BONE, BONE2, RULE, INK_BG
BLUE_SOFT, ORANGE_SOFT = BLUE_DIM, RED_DIM
SERIF = '"Source Serif", Georgia, serif'
MONO = '"Source Code Pro", ui-monospace, Consolas, monospace'
SANS = '"Source Sans", system-ui, sans-serif'
PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}

CSS = f"""
<style>
.block-container {{ padding-top: 2.4rem; max-width: 1180px; }}
h1, h2, h3 {{ font-family: {SERIF}; font-weight: 400 !important; letter-spacing: -0.01em; }}
h1 {{ font-size: 2.6rem !important; line-height: 1.1 !important; }}
[data-testid="stMetricValue"] {{ font-family: {MONO}; letter-spacing: -0.03em; }}
[data-testid="stMetric"] {{ background: {INK_BG2}; }}
code {{ font-family: {MONO}; }}
.ia-mono {{ font-family: {MONO}; font-variant-numeric: tabular-nums; }}
.ia-label {{ font: 500 .75rem/1.4 {MONO}; letter-spacing: .08em; text-transform: uppercase;
  color: {BONE3}; }}
.ia-intro {{ font-size: 1.15rem; color: {BONE2}; margin: -0.4rem 0 1.4rem; max-width: 60rem; }}
.ia-take {{ border-left: 2px solid {AMBER}; padding: .45rem 0 .45rem 1rem; margin: .2rem 0 1.6rem;
  color: {BONE2}; }}
.ia-take b {{ color: {BONE}; font-weight: 600; }}
.ia-card {{ border: 1px solid {RULE}; border-radius: 6px; padding: .9rem 1rem; background: {INK_BG2};
  height: 100%; }}
.ia-card h4 {{ margin: 0 0 .3rem; font: 400 1.1rem {SERIF}; color: {BONE}; }}
.ia-card p {{ margin: 0; color: {BONE2}; font-size: .92rem; }}
.ia-flow {{ display: flex; align-items: stretch; gap: .5rem; flex-wrap: wrap; margin: .4rem 0 1rem; }}
.ia-flow .ia-card {{ flex: 1 1 150px; border-top: 2px solid {AMBER}; }}
.ia-arrow {{ align-self: center; color: {BONE3}; font-size: 1.4rem; }}
.ia-quote {{ border-left: 2px solid {AMBER}; padding: .3rem .7rem; margin: .35rem 0;
  font: .95rem/1.55 {SERIF}; color: {BONE2}; }}
.ia-quote mark {{ background: {AMBER_DIM}; color: {BONE}; padding: 0 .15rem; border-radius: 2px; }}
.ia-badge {{ display: inline-block; font: 500 .7rem {MONO}; letter-spacing: .06em;
  text-transform: uppercase; padding: .05rem .45rem; border-radius: 3px; margin-right: .3rem; }}
.ia-pro {{ background: {BLUE_DIM}; color: #a9c6f2; }}
.ia-con {{ background: {RED_DIM}; color: #eab0a6; }}
.ia-neutral {{ border: 1px solid {RULE}; color: {BONE3}; }}
.ia-message {{ font: italic 1.25rem/1.5 {SERIF}; border-left: 2px solid {AMBER};
  padding: .2rem 0 .2rem 1.2rem; color: {BONE}; margin: 1.2rem 0; }}
/* hero de l'accueil */
.ia-hero {{ min-height: 78vh; display: flex; flex-direction: column; justify-content: center;
  padding: 1rem 0 2rem; }}
.ia-hero h1 {{ font: 400 clamp(2.6rem, 6vw, 5rem)/1.04 {SERIF} !important; margin: .6rem 0 1.6rem;
  max-width: 16ch; color: {BONE}; }}
.ia-hero h1 em {{ color: {AMBER}; }}
.ia-qa {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 2.5rem;
  border-top: 1px solid {RULE}; padding-top: 1rem; max-width: 62rem; }}
.ia-qa p {{ color: {BONE2}; margin: .35rem 0 0; font-size: 1.05rem; }}
.ia-qa strong {{ color: {BONE}; }}
.ia-bigs {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin-top: 2.2rem;
  border-top: 1px solid {RULE}; }}
.ia-big {{ padding: 1.2rem 1.5rem 0 0; }}
.ia-big + .ia-big {{ padding-left: 1.5rem; border-left: 1px solid {RULE}; }}
.ia-big .n {{ font: 500 clamp(2.6rem, 5.5vw, 4.4rem)/1 {MONO}; letter-spacing: -.04em; color: {BONE}; }}
.ia-big.neg .n {{ color: {BONE3}; }}
.ia-big .t {{ color: {BONE}; margin: .5rem 0 .15rem; font-size: 1rem; }}
.ia-big .s {{ color: {BONE3}; font-size: .88rem; }}
.ia-big .s .ia-mono {{ color: {BONE2}; }}
@media (max-width: 760px) {{ .ia-qa, .ia-bigs {{ grid-template-columns: 1fr; }}
  .ia-big + .ia-big {{ padding-left: 0; border-left: 0; border-top: 1px solid {RULE}; }} }}
/* parcours en 5 étapes : liens de page en cartes */
.st-key-ia-steps [data-testid="stPageLink"] a {{ border: 1px solid {RULE}; border-top: 2px solid {AMBER};
  border-radius: 6px; padding: .8rem .9rem; background: {INK_BG2}; min-height: 4.2rem; }}
.st-key-ia-steps [data-testid="stPageLink"] a:hover {{ border-color: {AMBER}; }}
.st-key-ia-steps [data-testid="stPageLink"] p {{ font: 400 1.05rem/1.25 {SERIF}; color: {BONE};
  white-space: normal; }}
.st-key-ia-pagetitle {{ display: none; }}
@keyframes ia-in {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: none; }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; transition: none !important; }} }}
</style>
"""

# Mode présentation : menus masqués, texte agrandi (pour projeter devant le jury).
PRESENTATION_CSS = """
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], header[data-testid="stHeader"],
[data-testid="stToolbar"], [data-testid="stDecoration"], footer { display: none !important; }
html { font-size: 21px; }
.block-container { max-width: 1500px; padding-top: 1.2rem; }
.ia-intro { font-size: 1.25rem; }
.ia-hero { min-height: 86vh; }
</style>
"""


THIN_RE = re.compile("(?<=[0-9])" + chr(0xA0) + "(?=[0-9%])")


def thin(text: str) -> str:
    """Espace fine insécable entre un chiffre et le suivant ou « % » (« 8 260 », « 85,3 % ») :
    l'espace insécable normale est trop large en police mono."""
    return THIN_RE.sub(chr(0x202F), text)


def setup() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def presentation_mode() -> bool:
    """Bouton « Mode présentation » (barre latérale) ; en mode présentation, barre de contrôle en
    haut de page (page précédente / suivante, quitter). Renvoie True si le mode est actif."""
    on = st.session_state.get("presentation", False)
    if on:
        st.markdown(PRESENTATION_CSS, unsafe_allow_html=True)
    return on


def intro(text: str) -> None:
    st.markdown(f'<p class="ia-intro">{text}</p>', unsafe_allow_html=True)


def takeaway(text: str) -> None:
    st.markdown(f'<div class="ia-take"><b>Ce qu\'il faut retenir :</b> {text}</div>',
                unsafe_allow_html=True)  # fmt: skip


def gloss(term: str) -> str:
    """Infobulle d'un terme technique : définition simple + renvoi à la page Glossaire."""
    t = glossary.find(term)
    return f"**{t.term}** : {t.simple} (Voir la page Glossaire.)"


def card(title: str, body: str, extra_class: str = "") -> str:
    return (f'<div class="ia-card {extra_class}"><h4>{escape(title)}</h4>'
            f"<p>{escape(body)}</p></div>")  # fmt: skip


def badge(text: str, kind: str) -> str:
    return f'<span class="ia-badge ia-{kind}">{escape(text)}</span>'


def quote(text: str) -> str:
    return f'<div class="ia-quote">« <mark>{escape(text)}</mark> »</div>'


def layout(fig: go.Figure, height: int = 380, **kw) -> go.Figure:
    """Gabarit Plotly commun : fond encre, grille discrète, texte os, chiffres en mono."""
    base = dict(
        height=height, template="none", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": SANS, "size": 13, "color": BONE},
        margin={"l": 10, "r": 20, "t": 30, "b": 40},
        hoverlabel={"bgcolor": INK_BG2, "bordercolor": RULE, "font": {"color": BONE}},
        legend={"orientation": "h", "y": 1.08, "x": 0, "font": {"color": BONE2}},
    )  # fmt: skip
    fig.update_layout(**{**base, **kw})  # les réglages de la page priment
    for axis in (fig.update_xaxes, fig.update_yaxes):
        axis(gridcolor=RULE, zeroline=False, linecolor=RULE,
             tickfont={"color": BONE2, "family": MONO}, title_font={"color": BONE2})  # fmt: skip
    return fig


def show(fig: go.Figure) -> None:
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)
