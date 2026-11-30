"""Construit le rapport final en trois versions à partir d'un seul gabarit et des JSON de résultats.

- reports/rapport_final.md  (+ reports/figures/*.svg)
- docs/rapport.html         (page web : sommaire latéral, glossaire cliquable, graphiques en ligne)
- reports/rapport_final.pdf (impression de la page HTML par Microsoft Edge sans interface)

Syntaxe du gabarit (src/investagents/report/rapport_template.md) :
- `{{clé}}`            -> chiffre lu par metrics.load() (erreur si la clé n'existe pas) ;
- `[[terme]]` ou `[[terme|texte affiché]]` -> lien vers le glossaire (erreur si terme absent) ;
- `@@fig:nom@@`        -> graphique de figures.FIGURES ;
- `@@glossary@@`       -> le glossaire complet.

Lancer : `uv run python -m investagents.report.build` (option --no-pdf pour sauter le PDF).
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
from html import escape
from pathlib import Path

from investagents.report import glossary
from investagents.report.figures import FIGURES
from investagents.report.metrics import ROOT, Metrics, load

TEMPLATE = Path(__file__).with_name("rapport_template.md")
RESUME_TEMPLATE = Path(__file__).with_name("resume_template.md")
RESUME_OUT = ROOT / "docs" / "resume_prof.md"
GUIDE_TEMPLATE = Path(__file__).with_name("guide_demo_template.md")
GUIDE_OUT = ROOT / "docs" / "guide_demo.md"
AIDE_TEMPLATE = Path(__file__).with_name("aide_memoire_template.md")
AIDE_OUT = ROOT / "docs" / "aide_memoire.md"
AIDE_HTML = ROOT / "docs" / "aide_memoire.html"
SCRIPT_TEMPLATE = Path(__file__).with_name("script_video_template.md")
SCRIPT_OUT = ROOT / "docs" / "script_video.md"
SPEECH_TEMPLATE = Path(__file__).with_name("speech_template.md")
SPEECH_OUT = ROOT / "docs" / "speech_diapositives.md"
SPEECH_WPM = 130  # débit oral posé, en mots par minute (hypothèse affichée dans le document)
DONNEES_TEMPLATE = Path(__file__).with_name("donnees_template.md")
DONNEES_OUT = ROOT / "docs" / "donnees.md"
BLOC_E_TEMPLATE = Path(__file__).with_name("blocE_template.md")
BLOC_E_OUT = ROOT / "reports" / "blocE_pays.md"
MD_OUT = ROOT / "reports" / "rapport_final.md"
FIG_DIR = ROOT / "reports" / "figures"
HTML_OUT = ROOT / "docs" / "rapport.html"
PDF_OUT = ROOT / "reports" / "rapport_final.pdf"
EDGE = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]

KEY_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")
LINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
FIG_RE = re.compile(r"^@@fig:([a-z]+)@@$", re.M)
H2_RE = re.compile(r"^## (\d+)\. (.+)$", re.M)


TABLE_RE = re.compile(r"^@@table:([a-z_]+)@@$", re.M)
FACTOR_LABELS = {
    "components": "Nombre de composantes (au-dessus de la médiane)",
    "implementing_agencies": "Nombre d'agences d'exécution (au-dessus de la médiane)",
    "cofinanciers": "Nombre de cofinanceurs (au-dessus de la médiane)",
    "first_operation": "Première opération (exclu des modèles)",
    "follow_on_phase": "Deuxième phase / suite d'un projet",
    "reform_to_adopt": "Réforme encore à adopter",
    "env_category": "Catégorie environnementale A",
    "overall_risk_rating": "Risque global élevé ou substantiel",
    "fiduciary_risk": "Risque fiduciaire élevé ou substantiel",
    "baseline_values": "Valeurs de référence des indicateurs",
    "lessons_problems": "Leçons : projet antérieur en difficulté",
    "fragility_conflict": "Fragilité / conflit",
    "weak_capacity": "Capacité faible de l'agence",
    "counterpart_funding": "Fonds de contrepartie requis",
    "resettlement": "Réinstallation de populations",
    "decentralized_implementation": "Exécution décentralisée",
    "pilot_innovative": "Projet pilote / innovant",
    "political_risk": "Risque politique cité",
    "economic_return_reported": "Rentabilité économique chiffrée",
}


def _table(name: str, m: Metrics) -> str:
    """Tableaux du bloc E, écrits depuis experiments/blocE/results.json (via metrics)."""
    from investagents.report.metrics import num, pct

    if name in ("e_words_fail", "e_words_success"):
        rows = m.raw["e_words"]["toward_failure" if name == "e_words_fail" else "toward_success"]
        lines = ["| # | Mot | Poids | Pays ? |", "| ---: | --- | ---: | --- |"]
        lines += [f"| {i} | {r['word']} | {num(r['coef'], 2, signed=True)} | "
                  f"{r['label'] or '—'} |" for i, r in enumerate(rows, 1)]  # fmt: skip
        return "\n".join(lines)
    if name == "e_factors":
        lines = ["| Facteur (présent) | Projets | Échec si présent | Échec si absent | "
                 "Effet [IC 95 %] | Poids dans M5 |",
                 "| --- | ---: | ---: | ---: | --- | ---: |"]  # fmt: skip
        for r in m.raw["e_factors"]:
            eff = {"value": 100 * r["effect"], "ci_low": 100 * r["ci_low"],
                   "ci_high": 100 * r["ci_high"]}  # fmt: skip
            effect = (f"{num(eff['value'], 1, signed=True)} pts [{num(eff['ci_low'], 1)} ; "
                      f"{num(eff['ci_high'], 1)}]")  # fmt: skip
            w = "exclu" if r["m5_weight"] is None else num(r["m5_weight"], 3, signed=True)
            lines.append(f"| {FACTOR_LABELS[r['factor']]} | {r['n_present']} | "
                         f"{pct(r['fail_present'])} | {pct(r['fail_absent'])} | {effect} | {w} |")
        return "\n".join(lines)
    raise KeyError(f"tableau inconnu : {name}")


def tables(text: str, m: Metrics) -> str:
    return TABLE_RE.sub(lambda g: _table(g.group(1), m), text)


def fill(text: str, m: Metrics) -> str:
    """Remplace chaque {{clé}} par le chiffre mis en forme ; erreur si une clé est inconnue."""

    def rep(match: re.Match) -> str:
        key = match.group(1)
        if key not in m.txt:
            raise KeyError(f"clé inconnue dans le gabarit : {key}")
        return m.txt[key]

    return tables(KEY_RE.sub(rep, text), m)


def template_keys(text: str) -> set[str]:
    return set(KEY_RE.findall(text))


def headings(text: str) -> list[tuple[str, str]]:
    return [(f"s-{n}", f"{n}. {t}") for n, t in H2_RE.findall(text)]


def _links(text: str, html: bool) -> str:
    """[[terme|affiché]] -> lien vers le glossaire (ancre de retour sur la 1re occurrence)."""
    seen: dict[str, int] = {}

    def rep(match: re.Match) -> str:
        term = glossary.find(match.group(1).strip())
        shown = (match.group(2) or match.group(1)).strip()
        k = seen.get(term.anchor, 0)
        seen[term.anchor] = k + 1
        ref = f"ref-{term.anchor}" + (f"-{k}" if k else "")
        if html:
            return f'<a class="gl" id="{ref}" href="#{term.anchor}">{escape(shown)}</a>'
        anchor = f'<a id="{ref}"></a>' if k == 0 else ""
        return f"{anchor}[{shown}](#{term.anchor})"

    return LINK_RE.sub(rep, text)


def _glossary_md(m: Metrics, linked: set[str]) -> str:
    out = []
    for t in sorted(glossary.TERMS, key=lambda t: t.term.lower()):
        back = f"#ref-{t.anchor}" if t.anchor in linked else "#sommaire"
        out += [
            f'<a id="{t.anchor}"></a>',
            f"### {t.term}",
            "",
            f"- **En simple :** {fill(t.simple, m)}",
            f"- **En technique :** {fill(t.technique, m)}",
            f"- **Dans notre projet :** {fill(t.exemple, m)}",
            "",
            f"[↩ retour au texte]({back})",
            "",
        ]
    return "\n".join(out)


def _glossary_html(m: Metrics, linked: set[str]) -> str:
    out = ['<div class="glossary">']
    for t in sorted(glossary.TERMS, key=lambda t: t.term.lower()):
        back = f"#ref-{t.anchor}" if t.anchor in linked else "#sommaire"
        out.append(
            f'<section class="term" id="{t.anchor}"><h3>{escape(t.term)}</h3><dl>'
            f"<dt>En simple</dt><dd>{escape(fill(t.simple, m))}</dd>"
            f"<dt>En technique</dt><dd>{escape(fill(t.technique, m))}</dd>"
            f"<dt>Dans notre projet</dt><dd>{escape(fill(t.exemple, m))}</dd></dl>"
            f'<a class="back" href="{back}" data-term="{t.anchor}">↩ retour au texte</a>'
            "</section>"
        )
    out.append("</div>")
    return "\n".join(out)


def _sommaire_md(heads: list[tuple[str, str]]) -> str:
    lines = ['<a id="sommaire"></a>', "**Sommaire**", ""]
    lines += [f"- [{t}](#{a})" for a, t in heads]
    return "\n".join(lines) + "\n"


def section_markdown(n: int, m: Metrics) -> str:
    """Section n du rapport (sans son titre), chiffres remplis, liens du glossaire en texte simple.

    Sert à la démo : ses pages « Limites » et « Les agents » reprennent le texte du rapport.
    """
    src = TEMPLATE.read_text(encoding="utf-8")
    parts = re.split(r"^## (\d+)\. .+$", src, flags=re.M)
    body = dict(zip(parts[1::2], parts[2::2], strict=True))[str(n)]
    body = LINK_RE.sub(lambda g: (g.group(2) or g.group(1)).strip(), body)
    return fill(body, m).strip()


def render_resume(m: Metrics) -> str:
    """Résumé de présentation pour le prof (docs/resume_prof.md, aussi affiché dans la démo)."""
    header = ("<!-- Fichier généré par `uv run python -m investagents.report.build` depuis "
              "src/investagents/report/resume_template.md : ne pas modifier à la main. -->\n")
    return header + fill(RESUME_TEMPLATE.read_text(encoding="utf-8"), m)


def _generated(template: Path) -> str:
    return (
        "<!-- Fichier généré par `uv run python -m investagents.report.build` depuis "
        f"src/investagents/report/{template.name} : ne pas modifier à la main. -->"
    ) + NL


NL = chr(10)


def render_guide(m: Metrics) -> str:
    """Guide de la démo orale (docs/guide_demo.md) : déroulé, phrases clés, questions du jury."""
    return _generated(GUIDE_TEMPLATE) + fill(GUIDE_TEMPLATE.read_text(encoding="utf-8"), m)


def render_script(m: Metrics) -> str:
    """Script de la vidéo (docs/script_video.md) : minuté, diapositives puis démo."""
    return _generated(SCRIPT_TEMPLATE) + fill(SCRIPT_TEMPLATE.read_text(encoding="utf-8"), m)


def speech_sections(text: str) -> list[tuple[str, str]]:
    """Découpe le texte oral en (titre de diapositive, texte à dire), dans l'ordre."""
    parts = re.split(r"^## ", text, flags=re.M)[1:]
    out = []
    for part in parts:
        head, _, body = part.partition(NL)
        body = re.sub(r"^\*≈[^\n]*\*$", "", body, flags=re.M)  # ligne de durée ajoutée au rendu
        out.append((head.strip(), " ".join(body.split())))
    return out


def speech_seconds(body: str) -> float:
    """Durée orale estimée d'un texte : nombre de mots / débit SPEECH_WPM."""
    return len(body.split()) * 60 / SPEECH_WPM


def render_speech(m: Metrics) -> str:
    """Texte oral des 16 diapositives (docs/speech_diapositives.md), avec la durée estimée de
    chacune et le total. Les durées sont calculées ici, en Python, à partir du nombre de mots."""
    text = fill(SPEECH_TEMPLATE.read_text(encoding="utf-8"), m)
    sections = speech_sections(text)
    total = 0.0
    for head, body in sections:
        sec = speech_seconds(body)
        total += sec
        line = f"*≈ {round(sec)} s · {len(body.split())} mots*"
        text = text.replace(f"## {head}{NL}", f"## {head}{NL}{NL}{line}{NL}", 1)
    mins, secs = divmod(round(total), 60)
    words = sum(len(b.split()) for _, b in sections)
    summary = (
        f"**Durée totale estimée : {mins} min {secs:02d} s** pour les {len(sections)} diapositives "
        f"({words} mots à {SPEECH_WPM} mots par minute). La démo vidéo vient ensuite."
    )
    text = text.replace("@@TOTAL@@", summary).replace("@@WPM@@", str(SPEECH_WPM))
    return _generated(SPEECH_TEMPLATE) + text


def render_donnees(m: Metrics) -> str:
    """Description des données (docs/donnees.md) : sources, traitements, versionnement."""
    return _generated(DONNEES_TEMPLATE) + fill(DONNEES_TEMPLATE.read_text(encoding="utf-8"), m)


def render_aide(m: Metrics) -> str:
    """Aide-mémoire d'une page (docs/aide_memoire.md) : les 5 chiffres à connaître."""
    return _generated(AIDE_TEMPLATE) + fill(AIDE_TEMPLATE.read_text(encoding="utf-8"), m)


AIDE_CSS = """
@page { size: A4; margin: 14mm 16mm; }
body { font: 10.5pt/1.42 system-ui, "Segoe UI", sans-serif; color: #111;
       max-width: 180mm; margin: 0 auto; }
h1 { font: 600 17pt Georgia, serif; margin: 0 0 6pt; }
h2 { font: 600 12pt Georgia, serif; margin: 10pt 0 4pt; }
p, li { margin: 3pt 0; }
ul, ol { padding-left: 16pt; margin: 3pt 0; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0; }
th, td { border-bottom: 1px solid #ccc; padding: 3pt 4pt; text-align: left; vertical-align: top; }
td:nth-child(2) { white-space: nowrap; }
"""

AIDE_PAGE = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>InvestAgents : aide-mémoire</title>
<style>{css}</style>
</head>
<body>
{body}</body>
</html>
"""


def render_aide_html(m: Metrics) -> str:
    """Version imprimable (A4, une page) de l'aide-mémoire."""
    from markdown_it import MarkdownIt

    body = MarkdownIt("commonmark", {"html": True}).enable("table").render(render_aide(m))
    return AIDE_PAGE.format(css=AIDE_CSS, body=body)


def render_bloc_e(m: Metrics) -> str:
    """Rapport du bloc E (part du pays), chiffres lus dans experiments/blocE/results.json."""
    header = ("<!-- Fichier généré par `uv run python -m investagents.report.build` depuis "
              "src/investagents/report/blocE_template.md : ne pas modifier à la main. -->\n")
    return header + fill(BLOC_E_TEMPLATE.read_text(encoding="utf-8"), m)


def render_md(m: Metrics) -> tuple[str, dict[str, str]]:
    """Renvoie (markdown, {nom: svg})."""
    src = TEMPLATE.read_text(encoding="utf-8")
    heads = headings(src)
    text = fill(src, m)
    linked = {glossary.find(a.strip()).anchor for a, _ in LINK_RE.findall(text)}
    text = _links(text, html=False)
    text = H2_RE.sub(lambda g: f'<a id="s-{g.group(1)}"></a>\n\n## {g.group(1)}. {g.group(2)}',
                     text)  # fmt: skip
    first_h2 = text.index('<a id="s-0">')
    text = text[:first_h2] + _sommaire_md(heads) + "\n" + text[first_h2:]
    svgs = {name: FIGURES[name](m) for name in FIG_RE.findall(text)}
    text = FIG_RE.sub(lambda g: f"![{g.group(1)}](figures/{g.group(1)}.svg)", text)
    text = text.replace("@@glossary@@", _glossary_md(m, linked))
    header = ("<!-- Fichier généré par `uv run python -m investagents.report.build` : ne pas "
              "modifier à la main (modifier src/investagents/report/rapport_template.md). -->\n")
    return header + text, svgs


STATIC = Path(__file__).with_name("static")
CSS = (STATIC / "rapport.css").read_text(encoding="utf-8")

JS = (STATIC / "rapport.js").read_text(encoding="utf-8")


def render_html(m: Metrics) -> str:
    src = TEMPLATE.read_text(encoding="utf-8")
    heads = headings(src)
    text = fill(src, m)
    linked = {glossary.find(a.strip()).anchor for a, _ in LINK_RE.findall(text)}
    text = _links(text, html=True)
    text = H2_RE.sub(lambda g: f'<h2 id="s-{g.group(1)}">{g.group(1)}. {escape(g.group(2))}</h2>',
                     text)  # fmt: skip
    text = FIG_RE.sub(lambda g: f"<figure>{FIGURES[g.group(1)](m)}</figure>", text)
    text = text.replace("@@glossary@@", "GLOSSARY_PLACEHOLDER")
    from markdown_it import MarkdownIt  # import ici : la démo importe ce module sans markdown-it

    md = MarkdownIt("commonmark", {"html": True, "typographer": False}).enable("table")
    body = md.render(text).replace("<p>GLOSSARY_PLACEHOLDER</p>", _glossary_html(m, linked))
    first_h2 = body.index('<h2 id="s-0">')
    somm = ('<div class="sommaire" id="sommaire"><strong>Sommaire</strong><ol start="0">'
            + "".join(f'<li><a href="#{a}">{escape(t.split(". ", 1)[1])}</a></li>'
                      for a, t in heads) + "</ol></div>")  # fmt: skip
    body = body[:first_h2] + somm + body[first_h2:]
    toc = "".join(f'<a href="#{a}">{escape(t)}</a>' for a, t in heads)
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>InvestAgents : rapport final</title>
<meta name="description" content="Rapport final du projet InvestAgents : agents d'IA et machine
learning pour évaluer et sélectionner des projets de la Banque mondiale.">
<!-- Fichier généré par `uv run python -m investagents.report.build` (ne pas modifier). -->
<style>{CSS}</style>
</head>
<body>
<div class="layout">
<nav class="toc" aria-label="Sommaire">
<div class="brand">InvestAgents</div>
<div class="sub">Rapport final · sujet n°10</div>
{toc}
<div class="links"><a href="index.html">← Vitrine du projet</a>
<a href="https://github.com/frikaya12/investagents">Code sur GitHub</a></div>
</nav>
<main>
{body}
</main>
</div>
<script>{JS}</script>
</body>
</html>
"""


def find_edge() -> Path | None:
    for p in EDGE:
        if p.exists():
            return p
    found = shutil.which("msedge")
    return Path(found) if found else None


def render_pdf(html_path: Path, pdf_path: Path) -> None:
    edge = find_edge()
    if edge is None:
        raise RuntimeError("Microsoft Edge introuvable : PDF non généré")
    subprocess.run(
        [str(edge), "--headless", "--disable-gpu", "--no-pdf-header-footer",
         f"--print-to-pdf={pdf_path}", html_path.resolve().as_uri()],
        check=True, capture_output=True, timeout=180,
    )  # fmt: skip
    if not pdf_path.exists() or pdf_path.stat().st_size < 10_000:
        raise RuntimeError("PDF vide ou absent")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-pdf", action="store_true")
    args = parser.parse_args()
    m = load()
    md, svgs = render_md(m)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    for name, svg in svgs.items():
        (FIG_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")
    MD_OUT.write_text(md, encoding="utf-8")
    HTML_OUT.write_text(render_html(m), encoding="utf-8")
    from investagents.report import site  # vitrine docs/index.html, mêmes chiffres

    site.OUT.write_text(site.render(m), encoding="utf-8")
    RESUME_OUT.write_text(render_resume(m), encoding="utf-8")
    GUIDE_OUT.write_text(render_guide(m), encoding="utf-8")
    SCRIPT_OUT.write_text(render_script(m), encoding="utf-8")
    SPEECH_OUT.write_text(render_speech(m), encoding="utf-8")
    DONNEES_OUT.write_text(render_donnees(m), encoding="utf-8")
    AIDE_OUT.write_text(render_aide(m), encoding="utf-8")
    AIDE_HTML.write_text(render_aide_html(m), encoding="utf-8")
    BLOC_E_OUT.write_text(render_bloc_e(m), encoding="utf-8")
    print(f"écrit : {MD_OUT.relative_to(ROOT)}, {HTML_OUT.relative_to(ROOT)}, {len(svgs)} figures")
    if not args.no_pdf:
        render_pdf(HTML_OUT, PDF_OUT)
        print(f"écrit : {PDF_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
