"""Présentation de soutenance reports/presentation.pptx, générée depuis les résultats.

- Chiffres : lus dans `metrics.load()` (les mêmes JSON que le rapport, la vitrine et la démo).
- Graphiques : images PNG dessinées ici avec matplotlib à partir des mêmes données
  (`chart_auc`, `chart_diffs`, `chart_frontier`, recensement du nuage de points...), écrites dans
  reports/figures/deck_*.png.
- Style de la vitrine : fond encre, accent ambre, titres en serif (Cambria, livrée avec Office),
  texte en Calibri, chiffres en Consolas.
- Chaque diapositive a ses notes d'orateur (ce qu'Aya dit, en français simple).

Lancer : `uv run python -m investagents.report.presentation` (dépendances de développement :
python-pptx, matplotlib).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from investagents.report.metrics import (
    ROOT,
    Metrics,
    chart_auc,
    chart_diffs,
    chart_factor_weights,
    chart_frontier,
    load,
    num,
    pct,
)

OUT = ROOT / "reports" / "presentation.pptx"
FIG = ROOT / "reports" / "figures"

# --- palette de la vitrine ---
INK, SURFACE, RULE = "0E0F12", "15171B", "2A2C31"
BONE, BONE2, BONE3 = "ECE6DA", "BDB6A8", "8F897D"
AMBER, RED, BLUE = "F2A33A", "C9604F", "5A92E6"
SERIF, SANS, MONO = "Cambria", "Calibri", "Consolas"
VITRINE = "https://frikaya12.github.io/investagents/"
REPO = "https://github.com/frikaya12/investagents"
DEMO = "https://investagents.streamlit.app"


def h(c: str) -> str:
    return "#" + c


# ====================================================================== graphiques
def _mpl():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "figure.facecolor": h(INK), "axes.facecolor": h(INK), "savefig.facecolor": h(INK),
        "text.color": h(BONE), "axes.labelcolor": h(BONE2), "xtick.color": h(BONE2),
        "ytick.color": h(BONE2), "axes.edgecolor": h(RULE), "font.size": 12,
        "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
    })  # fmt: skip
    return plt


def _fr(x: float, nd: int = 2) -> str:
    return f"{x:.{nd}f}".replace(".", ",").replace("-", "−")


def fig_cloud(m: Metrics, path: Path, bands: bool) -> None:
    """Un point par projet (recensement), placé par année d'approbation ; ambre = échec."""
    plt = _mpl()
    rows = m.raw["site_rows"]
    years = sorted({r["approval_fy"] for r in rows})
    order = ["train", "valid", "test", "excluded", "vault"]
    xs, ys, cs, alphas = [], [], [], []
    k = 3  # points par ligne dans une colonne d'année
    for y in years:
        pts = [(f, s) for f in (1, 0) for s in order for r in rows
               if r["approval_fy"] == y and r["failure"] == f and r["split"] == s
               for _ in range(r["n"])]  # fmt: skip
        for i, (f, _split) in enumerate(pts):
            xs.append(y - 0.33 + (i % k) * 0.33)
            ys.append(i // k)
            cs.append(h(AMBER) if f else "#5f636b")
            alphas.append(1.0)
    fig, ax = plt.subplots(figsize=(12, 3.6), dpi=200)
    ax.scatter(xs, ys, s=2.2, c=cs, linewidths=0)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlim(years[0] - 1, years[-1] + 1)
    if bands:
        top = max(ys) + 4
        for a, b, name, dy in ((years[0] - 0.5, 2007.5, "entraînement ≤ 2007", 0),
                               (2007.5, 2011.5, "validation 2008–2011", 14),
                               (2011.5, 2017.5, "test 2012–2017", 0)):  # fmt: skip
            ax.axvline(b, color=h(BONE3), lw=0.8, ls="--")
            x = 1985 if a < 1990 else (a + b) / 2
            ax.text(x, top + dy, name, ha="center", va="bottom", color=h(BONE2), fontsize=10,
                    bbox={"facecolor": h(INK), "edgecolor": "none", "pad": 1.5})  # fmt: skip
        ax.set_ylim(-2, top + 30)
    fig.tight_layout()
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)


def _intervals(ax, rows, ref_key, zero: bool, xlim, xlabel):
    y = list(range(len(rows)))[::-1]
    for yi, r in zip(y, rows, strict=True):
        ref = 0 if zero else r[ref_key]
        good = r["lo"] > ref
        col = h(AMBER) if good else h(BONE2)
        ax.plot([r["lo"], r["hi"]], [yi, yi], color=col, lw=2.2, solid_capstyle="round")
        ax.scatter([r["value"]], [yi], s=70, color=col if good else h(INK), edgecolors=col,
                   linewidths=2, zorder=3)  # fmt: skip
        if not zero:
            ax.plot([r[ref_key]] * 2, [yi - 0.32, yi + 0.32], color=h(BONE2), lw=1.4, ls=(0, (2, 1.5)))
    if zero:
        ax.axvline(0, color=h(BONE2), lw=1.2)
    ax.set_yticks(y)
    ax.set_xlim(*xlim)
    ax.set_xlabel(xlabel)
    ax.grid(axis="x", color=h(RULE), lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.set_major_formatter(lambda v, _: _fr(v))


def fig_auc(m: Metrics, path: Path) -> None:
    plt = _mpl()
    rows = chart_auc(m)
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=200)
    _intervals(ax, rows, "base", False, (0.10, 0.45), "AUC-PR au test (classe « échec »), IC 95 %")
    ax.set_yticklabels([f"{r['short']} · {r['desc']}" for r in rows], fontsize=11)
    fig.tight_layout()
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)


def fig_diffs(m: Metrics, path: Path) -> None:
    plt = _mpl()
    rows = chart_diffs(m)
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=200)
    _intervals(ax, rows, None, True, (-0.10, 0.12), "Écart d'AUC-PR, mêmes projets (IC 95 %) · 0 = aucun apport")
    ax.set_xticks([-0.10, -0.05, 0, 0.05, 0.10])
    ax.set_yticklabels([f"{r['label']} · {r['question']}" for r in rows], fontsize=11)
    fig.tight_layout()
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)


def fig_factors(m: Metrics, path: Path) -> None:
    plt = _mpl()
    w = chart_factor_weights(m)
    rows = w[:6] + w[-4:]
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=200)
    y = list(range(len(rows)))[::-1]
    ax.barh(y, [r["weight"] for r in rows],
            color=[h(RED) if r["weight"] > 0 else h(BLUE) for r in rows], height=0.6)  # fmt: skip
    ax.set_yticks(y)
    ax.set_yticklabels([r["label"] for r in rows], fontsize=11)
    ax.axvline(0, color=h(BONE2), lw=1)
    ax.set_xlabel("poids dans M5 (vers l'échec → / ← vers la réussite)")
    ax.tick_params(axis="y", length=0)
    ax.xaxis.set_major_formatter(lambda v, _: _fr(v))
    fig.tight_layout()
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)


def fig_vault(m: Metrics, path: Path) -> None:
    plt = _mpl()
    t, v = m.raw["roc_m1"], m.raw["roc_vault_m1"]
    fig, ax = plt.subplots(figsize=(7.5, 2.8), dpi=200)
    for yi, d, col, name in ((1, t, h(BONE3), "test 2012–2017"), (0, v, h(AMBER), "coffre-fort")):
        ax.plot([d["ci_low"], d["ci_high"]], [yi, yi], color=col, lw=3, solid_capstyle="round")
        ax.scatter([d["value"]], [yi], s=110, color=col, zorder=3)
        ax.text(d["ci_high"] + 0.006, yi, name, va="center", color=col, fontsize=12)
    ax.axvline(0.5, color=h(BONE2), lw=1.2, ls=(0, (3, 2)))
    ax.text(0.5, 1.55, "hasard 0,5", ha="center", color=h(BONE2), fontsize=11)
    ax.set_ylim(-0.6, 1.8)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlim(0.42, 0.68)
    ax.set_xlabel("AUC-ROC de M1 (IC 95 %)")
    ax.xaxis.set_major_formatter(lambda v, _: _fr(v))
    fig.tight_layout()
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)


def fig_backtest(m: Metrics, path: Path) -> None:
    plt = _mpl()
    rd = json.loads((ROOT / "experiments/demo/random_draws.json").read_text(encoding="utf-8"))
    ours = m.raw["pf25"]["count_share_satisfactory"]
    m0 = m.raw["pf25_m0"]["count_share_satisfactory"]
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=200)
    ax.hist(rd["count_share"], bins=30, color="#3a3d44")
    ax.axvline(ours, color=h(AMBER), lw=3)
    ax.text(ours, ax.get_ylim()[1] * 0.92, f"  portefeuille ML {pct(ours)}", color=h(AMBER), fontsize=12)
    ax.axvline(m0, color=h(BONE2), lw=1.6, ls="--")
    ax.text(m0, ax.get_ylim()[1] * 1.0, f"contrôle M0 {pct(m0)}  ", color=h(BONE2), fontsize=11, ha="right",
            va="bottom")
    ax.set_xlabel("projets réussis · 1 000 portefeuilles au hasard (même pool)")
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f} %")
    fig.tight_layout()
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)


def fig_frontier(m: Metrics, path: Path) -> None:
    plt = _mpl()
    fr = chart_frontier(m)
    fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=200)
    for name, col in (("validation", h(BONE2)), ("test", h(AMBER))):
        pts = fr[name]["points"]
        x = list(range(len(pts)))
        ax.plot(x, [p["success"] for p in pts], color=col, lw=2.2, marker="o", label=name)
        rnd = fr[name]["random"]["success"]
        ax.axhline(rnd, color=col, lw=1, ls=":")
        left = name == "validation"
        ax.text(0 if left else len(pts) - 1, rnd, f"hasard {name} {pct(rnd)}", color=col,
                fontsize=9, ha="left" if left else "right", va="bottom" if left else "top")  # fmt: skip
    labels = [f"α = {_fr(p['alpha'], 2).rstrip('0').rstrip(',')}" for p in fr["test"]["points"]]
    labels[0] += chr(10) + "tout ML"
    labels[-1] += chr(10) + "tout comité"
    ax.set_xticks(range(len(fr["test"]["points"])))
    ax.set_xticklabels(labels)
    ax.set_ylabel("projets réussis")
    from matplotlib.ticker import MultipleLocator

    ax.yaxis.set_major_locator(MultipleLocator(0.02))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f} %")
    ax.legend(frameon=False, labelcolor=h(BONE2))
    ax.grid(axis="y", color=h(RULE), lw=0.8)
    fig.tight_layout()
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)


FIGURES = {
    "deck_nuage": lambda m, p: fig_cloud(m, p, False),
    "deck_decoupage": lambda m, p: fig_cloud(m, p, True),
    "deck_auc": fig_auc,
    "deck_ecarts": fig_diffs,
    "deck_facteurs": fig_factors,
    "deck_coffre": fig_vault,
    "deck_backtest": fig_backtest,
    "deck_frontiere": fig_frontier,
}


def build_figures(m: Metrics, fig_dir: Path = FIG) -> dict[str, Path]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    for name, f in FIGURES.items():
        path = fig_dir / f"{name}.png"
        f(m, path)
        out[name] = path
    return out


# ====================================================================== diapositives
class Deck:
    def __init__(self):
        from pptx import Presentation
        from pptx.util import Inches

        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(13.333), Inches(7.5)
        self.layout = self.prs.slide_layouts[6]  # vierge

    def set_link_color(self, color: str) -> None:
        """Les liens prennent la couleur « hlink » du thème (bleu foncé par défaut, illisible sur
        fond encre) : on la remplace dans le thème du masque."""
        from pptx.opc.constants import RELATIONSHIP_TYPE as RT

        theme = self.prs.slide_master.part.part_related_by(RT.THEME)
        xml = theme.blob.decode("utf-8")
        for tag in ("hlink", "folHlink"):
            xml, n = re.subn(rf"<a:{tag}>.*?</a:{tag}>",
                             f'<a:{tag}><a:srgbClr val="{color}"/></a:{tag}>', xml, flags=re.S)
            if n != 1:
                raise ValueError(f"couleur « {tag} » introuvable dans le thème")
        theme._blob = xml.encode("utf-8")

    def slide(self, notes: str):
        from pptx.dml.color import RGBColor

        s = self.prs.slides.add_slide(self.layout)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = RGBColor.from_string(INK)
        s.notes_slide.notes_text_frame.text = notes
        return s

    def text(self, s, x, y, w, hgt, runs, size=16, color=BONE, font=SANS, bold=False,
             align="left", spacing=None, name=None):  # fmt: skip
        """runs : str, ou liste de paragraphes ; un paragraphe = str ou liste de (texte, options)."""
        from pptx.dml.color import RGBColor
        from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
        from pptx.util import Inches, Pt

        box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(hgt))
        if name:
            box.name = name
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.TOP
        paras = [runs] if isinstance(runs, str) else runs
        for i, para in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER,
                           "right": PP_ALIGN.RIGHT}[align]  # fmt: skip
            if spacing:
                p.space_after = Pt(spacing)
            parts = [(para, {})] if isinstance(para, str) else para
            for txt, opt in parts:
                r = p.add_run()
                r.text = txt
                f = r.font
                f.name = opt.get("font", font)
                f.size = Pt(opt.get("size", size))
                f.bold = opt.get("bold", bold)
                f.italic = opt.get("italic", False)
                f.color.rgb = RGBColor.from_string(opt.get("color", color))
                if opt.get("link"):
                    r.hyperlink.address = opt["link"]
        return box

    def label(self, s, txt, y=0.42):
        # .upper() changerait α en Α (alpha grec majuscule, qui ressemble à un A)
        self.text(s, 0.6, y, 12, 0.3, txt.upper().replace("Α", "α"), size=11, color=AMBER, font=MONO)

    def title(self, s, txt, y=0.75, size=34):
        self.text(s, 0.6, y, 12.1, 1.0, txt, size=size, font=SERIF)

    def card(self, s, x, y, w, hgt, fill=SURFACE, line=RULE):
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.util import Inches, Pt

        shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w),
                                 Inches(hgt))  # fmt: skip
        shp.adjustments[0] = 0.06
        shp.fill.solid()
        shp.fill.fore_color.rgb = RGBColor.from_string(fill)
        shp.line.color.rgb = RGBColor.from_string(line)
        shp.line.width = Pt(1)
        shp.shadow.inherit = False
        return shp

    def arrow(self, s, x1, y1, x2, y2, color=AMBER):
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_CONNECTOR
        from pptx.util import Inches, Pt

        c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2),
                                   Inches(y2))  # fmt: skip
        c.line.color.rgb = RGBColor.from_string(color)
        c.line.width = Pt(1.75)
        ln = c.line._get_or_add_ln()
        from lxml import etree

        tail = etree.SubElement(ln, "{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd")
        tail.set("type", "triangle")

    def image(self, s, path, x, y, w=None, hgt=None):
        from pptx.util import Inches

        kw = {}
        if w:
            kw["width"] = Inches(w)
        if hgt:
            kw["height"] = Inches(hgt)
        return s.shapes.add_picture(str(path), Inches(x), Inches(y), **kw)

    def stat(self, s, x, y, w, number, caption, color=BONE, size=48):
        self.text(s, x, y, w, 0.9, number, size=size, font=MONO, color=color)
        self.text(s, x, y + 0.95, w, 0.9, caption, size=13, color=BONE2)

    def footer(self, s, n):
        self.text(s, 0.6, 7.02, 8, 0.3, "InvestAgents · projet de machine learning, sujet n°10",
                  size=10, color=BONE3)  # fmt: skip
        self.text(s, 11.7, 7.02, 1.03, 0.3, str(n), size=10, color=BONE3, font=MONO, align="right")


def build(m: Metrics | None = None, out: Path = OUT, fig_dir: Path = FIG) -> Path:
    m = m or load()
    t, r = m.txt, m.raw
    figs = build_figures(m, fig_dir)
    d = Deck()
    d.set_link_color(AMBER)
    n = 0

    def nxt(notes):
        nonlocal n
        n += 1
        s = d.slide(notes)
        if n > 1:
            d.footer(s, n)
        return s

    # 1. Titre
    s = nxt("Bonjour. Je m'appelle Aya. Mon projet pose une question simple : des agents d'IA "
            "peuvent-ils aider à choisir quels projets financer ? Pour y répondre, j'ai pris "
            f"{t['n_exploitable']} vrais projets de la Banque mondiale, dont on connaît la fin. "
            "Je vais vous montrer ce que les agents font bien, et ce qu'ils ne font pas.")
    d.text(s, 0.8, 0.9, 11, 0.4, "PROJET DE MACHINE LEARNING · SUJET N°10", size=12, color=AMBER,
           font=MONO)  # fmt: skip
    d.text(s, 0.8, 1.5, 11.5, 3.2, [[("Des agents d'IA savent-ils ", {}), ("choisir", {"color": AMBER, "italic": True}),
                                    (" les projets à financer ?", {})]], size=54, font=SERIF)  # fmt: skip
    d.text(s, 0.8, 4.75, 11, 0.5, "IA agentique pour la décision d'investissement multicritère : "
           "évaluation et sélection de projets", size=18, color=BONE2)  # fmt: skip
    d.text(s, 0.8, 5.9, 6, 0.4, f"{t['n_exploitable']} projets réels de la Banque mondiale",
           size=16, font=MONO, color=BONE)  # fmt: skip
    d.text(s, 0.8, 6.35, 8, 0.4, "Aya · élève ingénieure data science / IA · novembre 2026", size=14,
           color=BONE3)  # fmt: skip

    # 2. Contexte
    s = nxt("La Banque mondiale finance des milliers de projets : routes, écoles, réformes. Chaque "
            "projet a un dossier écrit avant le financement. Une fois le projet terminé, une "
            "évaluation indépendante, l'IEG, dit s'il a réussi. Ici, chaque point est un projet. "
            f"En ambre, ceux qui ont échoué : {t['fail_census']}. Choisir, c'est décider sous "
            "incertitude, avec un budget limité.")
    d.label(s, "Contexte")
    d.title(s, "Financer, c'est parier sur des projets dont on ne connaît pas la fin")
    d.image(s, figs["deck_nuage"], 0.6, 1.95, w=12.1)
    d.text(s, 0.6, 5.75, 3.8, 1.1, [[("Chaque point ", {"bold": True}), ("est un projet, placé selon son année d'approbation.", {})]],
           size=15, color=BONE2)  # fmt: skip
    d.text(s, 4.7, 5.75, 3.8, 1.1, [[(t["fail_census"], {"font": MONO, "color": AMBER, "bold": True}),
                                     (" des projets échouent selon l'évaluation indépendante (IEG).", {})]],
           size=15, color=BONE2)  # fmt: skip
    d.text(s, 8.8, 5.75, 3.9, 1.1, "Le dossier écrit avant le financement est la seule information "
           "disponible au moment de choisir.", size=15, color=BONE2)  # fmt: skip

    # 3. Problématique et objectifs
    s = nxt("Ma question de recherche : un comité d'agents d'IA, qui lit le dossier et débat, classe-t-il "
            "les projets mieux qu'un modèle de machine learning classique ? Et ses notes apportent-elles "
            "une information en plus ? J'ai trois objectifs : évaluer chaque projet, choisir un "
            "portefeuille sous budget avec plusieurs critères, et expliquer chaque décision.")
    d.label(s, "Problématique et objectifs")
    d.title(s, "Un comité d'agents classe-t-il les projets mieux qu'un modèle classique ?")
    d.card(s, 0.6, 2.2, 5.6, 4.2)
    d.text(s, 0.95, 2.5, 5.0, 0.4, "QUESTION DE RECHERCHE", size=11, color=AMBER, font=MONO)
    d.text(s, 0.95, 2.95, 5.0, 3.3, ["Le comité d'agents classe-t-il les projets mieux qu'un "
           "gradient boosting sur variables chiffrées, ou qu'un modèle simple sur le texte ?",
           "Ses notes apportent-elles une information en plus ?",
           "Vérité terrain : la note IEG, satisfaisant (MS, S, HS) contre non satisfaisant (MU, U, HU)."],
           size=16, spacing=10)  # fmt: skip
    for i, (k, v) in enumerate([("1 · Évaluer", "prédire, avant l'approbation, le risque d'échec"),
                                ("2 · Sélectionner", "choisir un portefeuille sous budget, sur plusieurs critères"),
                                ("3 · Expliquer", "justifier chaque note par des phrases du dossier")]):  # fmt: skip
        y = 2.2 + i * 1.45
        d.text(s, 6.8, y, 5.9, 0.5, k, size=22, font=SERIF)
        d.text(s, 6.8, y + 0.55, 5.9, 0.7, v, size=15, color=BONE2)

    # 4. Fondements théoriques
    s = nxt("Six outils théoriques. Les agents : des modèles de langage à qui l'on donne des rôles et qui "
            "débattent. Le texte : TF-IDF et régression logistique. Les variables chiffrées : le "
            "gradient boosting. La calibration de Platt rend les probabilités honnêtes. On mesure avec "
            "l'AUC-PR et l'AUC-ROC, avec un bootstrap pour l'incertitude. Et on choisit avec un sac à "
            "dos exact, sur des critères inspirés de l'OCDE.")
    d.label(s, "Fondements théoriques")
    d.title(s, "Six briques, toutes classiques et vérifiables")
    items = [("Agents LLM et débat", "rôles Pour / Contre, critique, Juge ; le désaccord force à citer des preuves"),
             ("TF-IDF + régression logistique", "poids des mots rares et utiles, puis un score linéaire"),
             ("Gradient boosting", "des arbres courts qui corrigent les erreurs des précédents"),
             ("Calibration de Platt", "une régression logistique sur le score, apprise sur la validation"),
             ("AUC-PR, AUC-ROC, bootstrap", "qualité du classement ; intervalles par rééchantillonnage"),
             ("Sac à dos CP-SAT, OCDE-CAD", "sélection exacte sous budget ; 5 critères d'évaluation")]  # fmt: skip
    for i, (k, v) in enumerate(items):
        x, y = 0.6 + (i % 3) * 4.1, 2.15 + (i // 3) * 2.3
        d.card(s, x, y, 3.85, 2.05)
        d.text(s, x + 0.3, y + 0.3, 3.3, 0.6, k, size=19, font=SERIF)
        d.text(s, x + 0.3, y + 1.0, 3.3, 1.0, v, size=14, color=BONE2)

    # 5. Données et anti-fuite
    s = nxt(f"Les données : {t['n_rated']} projets notés par l'IEG ; {t['n_exploitable']} ont un dossier "
            "d'évaluation daté avant leur approbation. Règle numéro un : aucune fuite. Les agents ne lisent "
            "que des documents antérieurs à l'approbation, jamais le rapport de fin de projet, et les noms "
            "sont masqués. Un test vérifie chaque règle.")
    d.label(s, "Données et anti-fuite")
    d.title(s, "Ne jamais laisser le modèle voir l'avenir")
    d.stat(s, 0.6, 2.2, 3.6, t["n_rated"], "projets notés par l'IEG (succès ou échec connu)")
    d.stat(s, 0.6, 4.3, 3.6, t["n_exploitable"], "avec un dossier d'évaluation daté avant l'approbation", color=AMBER)
    d.arrow(s, 2.0, 3.85, 2.0, 4.25)
    rules = ["Documents datés strictement avant l'approbation ; jamais de rapport de fin de projet",
             "Noms de projets et de pays masqués côté agents",
             "Variables post-projet interdites (garde testée dans le code)",
             "Pas de recherche web pour les agents ; le texte est une donnée, jamais une instruction",
             f"Test de mémorisation : {t['rec_recognized']} projets reconnus par le modèle de langage"]  # fmt: skip
    d.card(s, 4.9, 2.2, 7.8, 4.3)
    d.text(s, 5.25, 2.5, 7.2, 0.4, "LES RÈGLES, TOUTES VÉRIFIÉES PAR DES TESTS", size=11, color=AMBER, font=MONO)
    d.text(s, 5.25, 3.0, 7.2, 3.4, [[("— ", {"color": AMBER}), (x, {})] for x in rules], size=16, spacing=9)
    d.text(s, 0.6, 6.55, 12, 0.35, "Sources : IEG (CC BY 4.0), Projects API, Documents & Reports API, relevés IDA/IBRD.",
           size=11, color=BONE3)  # fmt: skip

    # 6. Découpage temporel et coffre-fort
    s = nxt("On apprend sur le passé, on teste sur l'avenir. Entraînement jusqu'en 2007, validation de 2008 à "
            "2011 pour tous les réglages, test de 2012 à 2017. Et un coffre-fort : les projets évalués en "
            "2025 ou après, mis de côté dès le début et ouverts une seule fois, à la fin.")
    d.label(s, "Découpage temporel et coffre-fort")
    d.title(s, "Apprendre sur le passé, tester sur l'avenir")
    d.image(s, figs["deck_decoupage"], 0.6, 1.9, w=12.1)
    for i, (k, v) in enumerate([(t["n_train"], "entraînement ≤ 2007"), (t["n_valid"], "validation 2008–2011 : tous les réglages"),
                                (t["n_test"], "test 2012–2017 : mesuré une fois"), (t["vault_n"], "coffre-fort : évalués en 2025+, ouvert à la fin")]):  # fmt: skip
        x = 0.6 + i * 3.1
        d.text(s, x, 5.65, 2.9, 0.5, k, size=26, font=MONO, color=AMBER if i == 3 else BONE)
        d.text(s, x, 6.2, 2.9, 0.7, v, size=13, color=BONE2)

    # 7. ML de référence
    s = nxt(f"Trois modèles de référence. M0 dit toujours le taux moyen : c'est le hasard. M1, un gradient "
            f"boosting sur des chiffres : {num(r['m1_aucpr']['value'])} contre {t['m0_aucpr']} pour le hasard. "
            f"M1-texte lit les mots du dossier : {num(r['m1t_aucpr']['value'])} contre {t['base_test_text']} "
            "sur les mêmes projets. C'est le meilleur modèle du projet, mais le signal reste faible.")
    d.label(s, "Machine learning de référence")
    d.title(s, "Le texte du dossier, lu par un modèle simple, prédit un peu")
    cols = [("M0 · taux de base", t["m0_aucpr"], "prédit toujours le taux moyen : c'est le hasard", BONE3),
            ("M1 · gradient boosting", num(r["m1_aucpr"]["value"]), f"variables chiffrées ex ante · hasard {t['m0_aucpr']} · test complet", BONE),
            ("M1-texte · TF-IDF + rég. logistique", num(r["m1t_aucpr"]["value"]), f"mots du dossier · hasard {t['base_test_text']} · {t['n_test_text']} projets avec texte", AMBER)]  # fmt: skip
    for i, (k, v, cap, col) in enumerate(cols):
        x = 0.6 + i * 4.1
        d.card(s, x, 2.2, 3.85, 3.6)
        d.text(s, x + 0.3, 2.5, 3.3, 0.7, k, size=17, font=SERIF)
        d.text(s, x + 0.3, 3.3, 3.3, 1.0, v, size=54, font=MONO, color=col)
        d.text(s, x + 0.3, 4.5, 3.3, 1.2, cap, size=13, color=BONE2)
    d.text(s, 0.6, 6.15, 12.1, 0.7, [[("AUC-PR au test", {"bold": True}), (" (classe « échec ») : le hasard vaut la part d'échecs de chaque échantillon. "
           f"Calibration de Platt : ECE {t['ece_before']} → {t['ece_after']}.", {})]], size=14, color=BONE2)  # fmt: skip

    # 8. Comité d'agents (schéma)
    s = nxt("Le comité d'agents. Pour chaque projet et chaque critère, un avocat Pour et un avocat Contre "
            "argumentent en citant les phrases du dossier par leur numéro. Un critique juge les arguments, "
            "ils se corrigent, puis un Juge donne cinq notes sur dix. Enfin, Python vérifie que chaque "
            f"phrase citée existe vraiment : {t['com_quotes_pct']} des citations sont retrouvées mot pour mot.")
    d.label(s, "Comité d'agents")
    d.title(s, "Un débat contradictoire, critère par critère, vérifié par Python")
    steps = [("Dossier ex ante", "daté avant l'approbation, noms masqués"), ("Pour / Contre", "5 critères, citations par numéro de phrase"),
             ("Critique", "juge chaque argument"), ("Raffinement", "les avocats se corrigent"),
             ("Juge", "5 notes sur 10, grille à ancres"), ("Vérification Python", "chaque citation retrouvée mot pour mot")]  # fmt: skip
    for i, (k, v) in enumerate(steps):
        x = 0.6 + i * 2.05
        d.card(s, x, 2.3, 1.8, 2.1, fill=SURFACE, line=AMBER if i in (1, 5) else RULE)
        d.text(s, x + 0.15, 2.5, 1.5, 0.7, k, size=16, font=SERIF, align="left")
        d.text(s, x + 0.15, 3.25, 1.5, 1.1, v, size=12, color=BONE2)
        if i < len(steps) - 1:
            d.arrow(s, x + 1.82, 3.35, x + 2.03, 3.35)
    d.stat(s, 0.6, 4.95, 3.6, t["com_judged"].replace(" / ", "/"), "projets notés, sans erreur")
    d.stat(s, 4.7, 4.95, 3.6, t["com_quotes_pct"], f"citations retrouvées ({t['com_quotes']})", color=AMBER)
    d.stat(s, 8.8, 4.95, 3.9, t["rec_recognized"], "projets reconnus de mémoire")

    # 9. Extraction des facteurs
    s = nxt("Une deuxième famille d'agents : les extracteurs. Ils répondent à 19 questions factuelles sur le "
            "dossier, par exemple : y a-t-il une réinstallation de populations ? L'agence a-t-elle une "
            f"capacité faible ? Toujours avec la phrase qui le prouve. Ces facteurs, seuls, prédisent un peu : "
            f"{t['m5_minus_m0']} au-dessus du hasard. Mais ils n'ajoutent rien au texte complet.")
    d.label(s, "Extraction des facteurs")
    d.title(s, "19 facteurs de risque, chacun avec sa phrase source")
    d.image(s, figs["deck_facteurs"], 0.5, 1.95, w=7.4)
    d.stat(s, 8.3, 2.1, 4.4, t["d_full_cit"], "citations valides des extracteurs", color=AMBER)
    d.stat(s, 8.3, 3.75, 4.4, t["m5_minus_m0"].split(" ")[0], f"facteurs seuls contre le hasard {t['m5_minus_m0'][len(t['m5_minus_m0'].split(' ')[0]):]}")
    d.stat(s, 8.3, 5.4, 4.4, t["m6_minus_text"].split(" ")[0], f"facteurs ajoutés au texte {t['m6_minus_text'][len(t['m6_minus_text'].split(' ')[0]):]} : rien de mesurable", color=BONE3)

    # 10. Résultats prédiction
    s = nxt("Voici tous les modèles, chacun mesuré sur son échantillon. Le trait pointillé est le hasard de cet "
            "échantillon. Un point plein ambre veut dire que l'intervalle est au-dessus du hasard. Le texte "
            f"du dossier se détache. Les notes du Juge, M3, sont au niveau du hasard : {num(r['c_m3_aucpr']['value'])} "
            f"contre {t['c_base']}.")
    d.label(s, "Résultats : prédire l'échec")
    d.title(s, "Le texte prédit un peu ; les notes du comité, non")
    d.image(s, figs["deck_auc"], 0.6, 1.85, w=8.8)
    d.text(s, 9.7, 2.1, 3.0, 4.4, [[("Pointillé", {"bold": True}), (" : hasard de l'échantillon (part d'échecs).", {})],
           [("Plein ambre", {"bold": True, "color": AMBER}), (" : intervalle au-dessus du hasard.", {})],
           [("M3", {"bold": True}), (f" (notes du Juge) : {num(r['c_m3_aucpr']['value'])} contre {t['c_base']}.", {})],
           [("M1-texte", {"bold": True}), (f" : {num(r['m1t_aucpr']['value'])} contre {t['base_test_text']}.", {})]],
           size=15, color=BONE2, spacing=14)  # fmt: skip

    # 11. Ce que les agents apportent vraiment
    s = nxt("Pour savoir si une source ajoute quelque chose, on compare deux modèles sur exactement les mêmes "
            "projets. Si l'intervalle franchit zéro, l'apport n'est pas mesurable. Les notes, le débat, les "
            "facteurs : rien de mesurable en plus du texte. Ce que les agents apportent vraiment, c'est "
            "l'explication : chaque note et chaque facteur s'appuie sur des phrases vérifiées.")
    d.label(s, "Ce que les agents apportent vraiment")
    d.title(s, "Ils expliquent ; ils ne prédisent pas mieux que le texte")
    d.image(s, figs["deck_ecarts"], 0.6, 1.85, w=8.4)
    d.card(s, 9.3, 2.0, 3.45, 2.1)
    d.text(s, 9.55, 2.2, 3.0, 0.4, "APPORTENT", size=11, color=AMBER, font=MONO)
    d.text(s, 9.55, 2.6, 3.0, 1.4, "des justifications vérifiables et des facteurs de risque lisibles", size=15)
    d.card(s, 9.3, 4.35, 3.45, 2.1)
    d.text(s, 9.55, 4.55, 3.0, 0.4, "N'APPORTENT PAS", size=11, color=BONE3, font=MONO)
    d.text(s, 9.55, 4.95, 3.0, 1.4, f"de prédiction en plus du texte : notes {t['m4_minus_text'].split(' ')[0]}, "
           f"facteurs {t['m6_minus_text'].split(' ')[0]}", size=15)  # fmt: skip

    # 12. Coffre-fort
    s = nxt(f"La leçon des données neuves. Sur le test, M1 avait une AUC-ROC de {num(r['roc_m1']['value'])}. Sur le "
            f"coffre-fort, jamais vu : {num(r['roc_vault_m1']['value'])}. L'intervalle contient 0,5, le hasard. Nos "
            "chiffres de test étaient optimistes, et je le dis. Le serveur de documents ayant refusé les "
            f"téléchargements, le modèle texte n'a été mesuré que sur {t['vault_text_n']} projets, sans conclusion.")
    d.label(s, "Coffre-fort")
    d.title(s, "Ouvert une seule fois, le coffre-fort fait retomber le modèle au hasard")
    d.text(s, 0.6, 2.1, 12, 1.3, [[(num(r["roc_m1"]["value"]), {"color": BONE3}), ("  →  ", {"color": AMBER}),
                                   (num(r["roc_vault_m1"]["value"]), {})]], size=72, font=MONO)  # fmt: skip
    d.text(s, 0.6, 3.5, 7, 0.4, f"AUC-ROC de M1 : test 2012–2017 {t['roc_m1'].split(' ', 1)[1]} → coffre-fort "
           f"{t['roc_vault_m1'].split(' ', 1)[1]}", size=14, color=BONE2)  # fmt: skip
    d.image(s, figs["deck_coffre"], 0.6, 4.05, w=7.0)
    d.text(s, 8.1, 4.2, 4.6, 2.6, [f"{t['vault_n']} projets évalués en 2025 ou après, mis de côté dès le début.",
           "Le signal des variables chiffrées ne se transfère pas : le test était optimiste.",
           f"Modèle texte mesuré sur {t['vault_text_n']} projets seulement : non concluant."],
           size=15, color=BONE2, spacing=12)  # fmt: skip

    # 13. Sélection et curseur α
    s = nxt(f"Décider sous budget. Un sac à dos exact choisit les projets qui tiennent dans 25 % du budget. Avec "
            f"les probabilités du ML, le portefeuille réussit à {t['pf25_share']}, contre {t['pf25_random']} en "
            f"moyenne pour des portefeuilles tirés au hasard. Avec la seule taille des projets : {t['pf25_m0']}. "
            f"Attention, c'est fragile : {t['bt_text']} sur un pool voisin. Le curseur alpha mélange ML et comité ; "
            "aucun alpha n'est recommandé, c'est au décideur.")
    d.label(s, "Sélection et curseur α")
    d.title(s, "Choisir sous budget avec le ML bat le hasard")
    d.image(s, figs["deck_backtest"], 0.5, 1.9, w=6.3)
    d.image(s, figs["deck_frontiere"], 6.9, 1.9, w=6.0)
    d.text(s, 0.6, 5.25, 6.0, 1.6, [[(t["pf25_share"], {"font": MONO, "color": AMBER, "bold": True, "size": 22}),
           (f"  de projets réussis, contre {t['pf25_random']} au hasard (95 % des tirages entre {t['pf25_random_band']}).", {})],
           [("Fragile : ", {"bold": True}), (f"{t['bt_text']} sur un pool voisin ({t['bt_pool_gap']} projets de moins).", {})]],
           size=14, color=BONE2, spacing=8)  # fmt: skip
    d.text(s, 7.0, 5.25, 5.7, 1.6, ["Score = α × probabilité ML + (1 − α) × note du comité.",
           f"Au test, écarts dans le bruit ; en validation, passer de α = 1 à α = 0 coûte {t['frv_success_change']}. "
           "Aucun α recommandé : c'est au décideur."], size=14, color=BONE2, spacing=8)  # fmt: skip

    # 14. Limites
    s = nxt(f"Les limites, sans les cacher. Le signal est faible : au mieux {t['roc_max']} d'AUC-ROC. Le test a été "
            "consulté une fois en phase 2. Le backtest est instable. Le coffre-fort est incomplet. Le masquage "
            "laisse des villes et des sigles. Et un seul passage d'un petit modèle de langage, faute de quota.")
    d.label(s, "Limites")
    d.title(s, "Ce qu'il faut savoir avant de citer ces chiffres")
    lim = [("Signal faible", f"meilleure AUC-ROC {t['roc_max']} : un classement, pas une prédiction"),
           ("Test consulté", "une fois en phase 2 ; d'où le coffre-fort"),
           ("Backtest instable", f"{t['pf25_share']} / {t['bt_text']} selon le pool"),
           ("Coffre-fort incomplet", f"texte mesuré sur {t['vault_text_n']} projets"),
           ("Masquage imparfait", "villes et sigles restent ; test de mémoire négatif"),
           ("Un seul passage", "modèle 7B, quota gratuit : ni ablations, ni prompt unique")]  # fmt: skip
    for i, (k, v) in enumerate(lim):
        x, y = 0.6 + (i % 2) * 6.15, 2.15 + (i // 2) * 1.5
        d.text(s, x, y, 0.7, 0.5, f"{i + 1:02d}", size=20, font=MONO, color=AMBER)
        d.text(s, x + 0.75, y, 5.2, 0.5, k, size=20, font=SERIF)
        d.text(s, x + 0.75, y + 0.5, 5.2, 0.8, v, size=14, color=BONE2)

    # 15. Conclusion
    s = nxt("Pour conclure. Le machine learning prédit faiblement, et moins bien sur des données neuves. Les agents "
            "justifient chaque décision avec des sources vérifiées et extraient des facteurs lisibles, mais "
            "n'ajoutent rien au texte complet pour prédire. Le résultat principal est négatif pour la prédiction, "
            "positif pour l'explication. Un résultat négatif, établi proprement, vaut mieux qu'un succès fragile.")
    d.label(s, "Conclusion")
    d.text(s, 0.6, 1.1, 12, 2.6, "Le machine learning prédit faiblement ; les agents justifient chaque décision "
           "avec des sources vérifiées, mais n'ajoutent rien au texte complet pour prédire.", size=34, font=SERIF)  # fmt: skip
    for i, (k, v, col) in enumerate([(num(r["m1t_aucpr"]["value"]), f"AUC-PR du texte · hasard {t['base_test_text']}", BONE),
                                     (num(r["c_m3_aucpr"]["value"]), f"AUC-PR des notes · hasard {t['c_base']}", BONE3),
                                     (t["com_quotes_pct"], "citations vérifiées par Python", AMBER)]):  # fmt: skip
        d.stat(s, 0.6 + i * 4.1, 4.4, 3.8, k, v, color=col, size=54)

    # 16. Démo et liens
    s = nxt("Place à la démo. Je vais ouvrir une fiche projet, rejouer le débat des agents enregistré, montrer les "
            "citations vérifiées, puis révéler l'issue réelle. Tout est en ligne : la vitrine, le rapport, le "
            "code et la démo. Merci de votre attention.")
    d.label(s, "Démo et liens")
    d.title(s, "Place à la démo")
    links = [("Vitrine", VITRINE), ("Rapport final", VITRINE + "rapport.html"), ("Code et données", REPO),
             ("Démo Streamlit", DEMO)]
    for i, (k, v) in enumerate(links):
        y = 2.2 + i * 1.05
        d.text(s, 0.6, y, 3.2, 0.5, k, size=22, font=SERIF)
        d.text(s, 3.9, y + 0.07, 8.8, 0.5, [[(v, {"link": v})]], size=15, font=MONO, color=AMBER)
    d.text(s, 0.6, 6.4, 12, 0.4, "Données IEG © Banque mondiale, CC BY 4.0 · débat adapté de DIALECTIC (MIT) · "
           "Qwen2.5-7B-Instruct (Apache 2.0) · code MIT", size=11, color=BONE3)  # fmt: skip

    out.parent.mkdir(parents=True, exist_ok=True)
    d.prs.save(str(out))
    return out


def main() -> None:
    path = build()
    print(f"écrit : {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
