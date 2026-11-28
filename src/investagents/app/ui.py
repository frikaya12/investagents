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
.ia-big .n .pct {{ font-size: .55em; margin-left: .12em; }}
.ia-big .t {{ color: {BONE}; margin: .5rem 0 .15rem; font-size: 1rem; }}
.ia-big .s {{ color: {BONE3}; font-size: .88rem; }}
.ia-big .s .ia-mono {{ color: {BONE2}; }}
@media (max-width: 760px) {{ .ia-qa, .ia-bigs {{ grid-template-columns: 1fr; }}
  .ia-big + .ia-big {{ padding-left: 0; border-left: 0; border-top: 1px solid {RULE}; }} }}
/* parcours en 5 étapes : liens de page en cartes */
.st-key-ia-steps [data-testid="stPageLink"] a {{ border: 1px solid {RULE}; border-top: 2px solid {AMBER};
  border-radius: 6px; padding: .8rem .9rem; background: {INK_BG2}; min-height: 4.2rem; }}
.st-key-ia-steps [data-testid="stPageLink"] a:hover {{ border-color: {AMBER}; }}
.st-key-ia-steps [data-testid="stPageLink"], .st-key-ia-steps [data-testid="stPageLink"] a {{ width: 100%; display: flex; }}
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
.ia-hero { min-height: auto; padding-top: .4rem; }
.ia-hero h1 { font-size: clamp(2.4rem, 4vw, 4.2rem) !important; max-width: 24ch; margin: .4rem 0 1.2rem; }
.ia-bigs { margin-top: 1.4rem; }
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


# --- scripts insérés par st.html : compatibles avec le nettoyeur DOMPurify ---
_SCRIPT_RE = re.compile(r"(<script>)(.*?)(</script>)", re.S)
_TAG_LIKE = re.compile(r"<(?=[/A-Za-z!])")
_BS = chr(92)  # barre oblique inverse


def safe_script(html: str) -> str:
    """DOMPurify (st.html) supprime un script dont le texte ressemble à des balises. On écrit donc
    les « < » suivis d'une lettre sous la forme équivalente « BS x3c » (BS = barre oblique
    inverse), valable dans les chaînes JavaScript."""
    return _SCRIPT_RE.sub(lambda g: g.group(1) + _TAG_LIKE.sub(lambda _: _BS + "x3c", g.group(2)) + g.group(3),
                          html)  # fmt: skip


def json_for_script(obj) -> str:
    """JSON à insérer dans un script : « < » échappé (les données ne deviennent jamais du HTML)."""
    import json

    return json.dumps(obj, ensure_ascii=False).replace("<", _BS + "u003c")


DOT_CHART = """
<div id="__ID__" class="ia-dots"></div>
<script>
(function init(tries) {
  const box = document.getElementById("__ID__");
  if (!box) { if (tries < 200) setTimeout(() => init(tries + 1), 50); return; }
  if (box.dataset.ready) return; box.dataset.ready = "1";
  const C = __CFG__, NS = "http://www.w3.org/2000/svg";
  const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const f = x => (C.signed && x > 0.0005 ? "+" : "") + x.toFixed(C.nd).replace(".", ",").replace("-", "\u2212");
  const el = (p, t, a) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); p.appendChild(e); return e; };
  const tip = document.createElement("div"); tip.className = "ia-tip"; box.appendChild(tip);
  let k = 1;  // état final exact par défaut ; l'animation repart du hasard (ou de zéro) une seule fois
  function draw() {
    box.querySelectorAll("svg").forEach(s => s.remove());
    const W = Math.max(box.clientWidth, 320), narrow = W < 640, left = narrow ? 8 : C.left, rowH = narrow ? 58 : 46, top = 16, bottom = 40;
    const H = top + bottom + rowH * C.rows.length, x0 = narrow ? 8 : left, x1 = W - 16;
    const sx = v => x0 + (v - C.min) / (C.max - C.min) * (x1 - x0);
    const svg = el(box, "svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img", "aria-label": C.aria });
    box.insertBefore(svg, tip);
    for (const t of C.ticks) {
      el(svg, "line", { x1: sx(t), x2: sx(t), y1: top, y2: H - bottom, stroke: "#2a2c31" });
      const tx = el(svg, "text", { x: sx(t), y: H - bottom + 18, "text-anchor": "middle", fill: "#8f897d", "font-size": 11, "font-family": "Source Code Pro, monospace" });
      tx.textContent = (C.signed && t > 0 ? "+" : "") + t.toFixed(2).replace(".", ",").replace("-", "−");
    }
    const ax = el(svg, "text", { x: (x0 + x1) / 2, y: H - 6, "text-anchor": "middle", fill: "#bdb6a8", "font-size": 12 });
    ax.textContent = C.xlabel;
    if (C.zero) el(svg, "line", { x1: sx(0), x2: sx(0), y1: top - 6, y2: H - bottom, stroke: "#bdb6a8", "stroke-width": 1.2 });
    C.rows.forEach((r, i) => {
      const y = top + rowH * i + rowH / 2 + (narrow ? 10 : 0), ref = C.zero ? 0 : r.base;
      const name = el(svg, "text", { x: narrow ? x0 : 8, y: narrow ? y - 22 : y - 3, fill: "#ece6da", "font-size": 13 });
      name.textContent = r.label;
      if (!narrow && r.sub) { const s = el(svg, "text", { x: 8, y: y + 13, fill: "#8f897d", "font-size": 11 }); s.textContent = r.sub; }
      if (!C.zero) el(svg, "line", { x1: sx(r.base), x2: sx(r.base), y1: y - 12, y2: y + 12, stroke: "#bdb6a8", "stroke-width": 1.5, "stroke-dasharray": "3 2" });
      const good = r.lo > ref, col = good ? "#f2a33a" : "#bdb6a8";
      const m = v => ref + (v - ref) * k;
      el(svg, "line", { x1: sx(m(r.lo)), x2: sx(m(r.hi)), y1: y, y2: y, stroke: col, "stroke-width": 2, "stroke-linecap": "round" });
      el(svg, "circle", { cx: sx(m(r.value)), cy: y, r: 6, fill: good ? col : "#0e0f12", stroke: col, "stroke-width": 2 });
      const hit = el(svg, "rect", { x: 0, y: y - rowH / 2, width: W, height: rowH, fill: "transparent" });
      hit.addEventListener("mousemove", ev => {
        tip.innerHTML = `<b>${r.label}</b><br>${C.measure} ${f(r.value)} [${f(r.lo)} ; ${f(r.hi)}]` +
          (C.zero ? "" : `<br>hasard de cet échantillon : ${f(r.base)}`) + (r.n ? ` · n = ${r.n}` : "");
        const b = box.getBoundingClientRect(); tip.style.opacity = 1;
        tip.style.left = Math.min(ev.clientX - b.left + 12, b.width - 260) + "px"; tip.style.top = (ev.clientY - b.top + 12) + "px";
      });
      hit.addEventListener("mouseleave", () => { tip.style.opacity = 0; });
    });
  }
  draw();
  const io = new IntersectionObserver(es => {
    if (!es[0].isIntersecting || REDUCED) return;
    io.disconnect(); const t0 = Date.now(); k = 0;
    (function tick() { const p = Math.min(1, (Date.now() - t0) / 1000); k = 1 - Math.pow(1 - p, 3); draw(); if (p < 1) setTimeout(tick, 16); })();
  }, { threshold: 0.3 });
  io.observe(box);
  let rw = box.clientWidth; window.addEventListener("resize", () => { if (box.isConnected && box.clientWidth !== rw) { rw = box.clientWidth; draw(); } });
})(0);
</script>
<style>
.ia-dots { position: relative; width: 100%; }
.ia-dots svg { display: block; overflow: visible; }
.ia-dots text { font-family: "Source Sans", sans-serif; }
.ia-tip { position: absolute; pointer-events: none; opacity: 0; transition: opacity .12s; background: #15171b; border: 1px solid #2a2c31;
  border-radius: 4px; padding: 6px 9px; font: 12px/1.45 "Source Code Pro", monospace; color: #ece6da; max-width: 280px; z-index: 5; }
</style>
"""


def dot_chart(key: str, rows: list[dict], *, zero: bool, vmin: float, vmax: float, ticks: list[float],
              xlabel: str, measure: str, aria: str, signed: bool = False, left: int = 260) -> None:
    """Graphique points + intervalles animé une seule fois à l'arrivée (SVG, st.html).

    rows : label, sub, value, lo, hi, base (hasard de l'échantillon) et n. Avec zero=True, la
    référence est 0 (écarts appariés). Point plein ambre : intervalle entièrement au-dessus de la
    référence. L'état final exact est dessiné d'abord ; l'animation part de la référence.
    """
    cfg = {"rows": rows, "zero": zero, "min": vmin, "max": vmax, "ticks": ticks, "xlabel": xlabel,
           "measure": measure, "aria": aria, "signed": signed, "nd": 3 if not zero else 3,
           "left": left}  # fmt: skip
    html = DOT_CHART.replace("__ID__", f"ia-dots-{key}").replace("__CFG__", json_for_script(cfg))
    st.html(safe_script(html), unsafe_allow_javascript=True)
