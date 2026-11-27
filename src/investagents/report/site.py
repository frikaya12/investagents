"""Vitrine docs/index.html, générée depuis les résultats (aucun chiffre tapé à la main).

Gabarit : src/investagents/report/site_template.html.
- `{{clé}}` est remplacé par `metrics.load().txt[clé]` (chiffre déjà mis en forme en français) ;
- `/*@@DATA@@*/null` est remplacé par un objet JSON avec les données des graphiques : comptes du
  recensement (nuage de points), écarts appariés, coffre-fort, frontière α, extrait de dossier.

L'extrait de dossier vient des sorties du comité (experiments/blocC/kaggle_run1/results.jsonl) :
phrases citées par les agents (déjà vérifiées mot pour mot par citations.py), arguments Pour /
Contre et note du Juge. Le projet est désigné par sa clé anonyme (C0350), jamais par son nom.

Lancer : `uv run python -m investagents.report.site` (aussi appelé par report.build).
"""

from __future__ import annotations

import csv
import json
import re
from html import escape
from pathlib import Path

from investagents.report.metrics import (
    CRITERIA_FR,
    ROOT,
    RUN_C,
    Metrics,
    chart_diffs,
    chart_frontier_portfolios,
    load,
)

TEMPLATE = Path(__file__).with_name("site_template.html")
OUT = ROOT / "docs" / "index.html"
KEY_RE = re.compile(r"\{\{([a-z0-9_]+)\}\}")
THIN_RE = re.compile("(?<=[0-9])\u00a0(?=[0-9])")

# Extrait montré : un dossier du TEST, choisi parce que ses phrases citées ne contiennent ni nom
# de pays ni nom de ville (le masquage en laisse parfois, limite 5), et que Pour et Contre y citent
# des phrases différentes. Deux critères seulement, pour rester lisible.
EXCERPT_KEY = "C0350"
EXCERPT_CRITERIA = ("risk", "economic_efficiency")


def excerpt(key: str = EXCERPT_KEY, criteria: tuple[str, ...] = EXCERPT_CRITERIA) -> dict:
    recs = {}
    with (ROOT / RUN_C).open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                recs[r["key"]] = r
    r = recs[key]
    cits = {(c["criterion"], c["stance"]): c for c in r["citations"]}
    sentences: dict[int, str] = {}
    args = []
    for a in r["debate"]["arguments"]:
        if a["criterion"] not in criteria:
            continue
        c = cits[(a["criterion"], a["stance"])]
        if c["sentence_ids"] != a["sentence_ids"] or not c["valid"]:
            raise ValueError(f"citation non vérifiée : {key} {a['criterion']} {a['stance']}")
        sentences.update(zip(c["sentence_ids"], c["cited_text"], strict=True))
        args.append({"criterion": a["criterion"], "label": CRITERIA_FR[a["criterion"]],
                     "stance": a["stance"], "claim": a["claim"],
                     "ids": a["sentence_ids"]})  # fmt: skip
    scores = {s["criterion"]: s["score"] for s in r["judge"]["scores"]}
    with (ROOT / "experiments/blocC/sample.csv").open(encoding="utf-8") as fh:
        row = next(x for x in csv.DictReader(fh) if x["key"] == key)
    return {
        "key": key,
        "split": r["split"],
        "sector": row["global_practice"],
        "approval_fy": int(row["approval_fy"]),
        "failure": int(row["y_fail"]),
        "sentences": [{"id": i, "text": sentences[i]} for i in sorted(sentences)],
        "arguments": args,
        "scores": {c: scores[c] for c in criteria},
    }


def site_data(m: Metrics) -> dict:
    v = m.raw
    return {
        "census": v["site_rows"],
        "diffs": chart_diffs(m),
        "vault": {"test": v["roc_m1"], "vault": v["roc_vault_m1"]},
        "frontier": chart_frontier_portfolios(m),
        "excerpt": excerpt(),
        "big": [
            {"value": v["m1t_aucpr"]["value"], "lo": v["m1t_aucpr"]["ci_low"],
             "hi": v["m1t_aucpr"]["ci_high"], "base": v["base_test_text"], "scale": [0.15, 0.40]},
            {"value": v["c_m3_aucpr"]["value"], "lo": v["c_m3_aucpr"]["ci_low"],
             "hi": v["c_m3_aucpr"]["ci_high"], "base": v["c_base"], "scale": [0.15, 0.40]},
            {"value": v["pf25"]["count_share_satisfactory"], "lo": v["pf25"]["count_share_ci"][0],
             "hi": v["pf25"]["count_share_ci"][1], "base": v["pf25"]["random_count"],
             "base_lo": v["pf25_random_band"]["p2_5"], "base_hi": v["pf25_random_band"]["p97_5"],
             "scale": [0.70, 0.95]},
        ],
    }  # fmt: skip


PUNCT_RE = re.compile(r" ([;:?!%»])")
BLOCK_RE = re.compile(r"(<(?:style|script)\b.*?</(?:style|script)>)", re.S)


def french_spacing(html: str) -> str:
    """Espace insécable avant ; : ? ! % » dans le texte, jamais dans le CSS ni le JavaScript (où
    « a ? b : c » doit rester intact). Le JavaScript applique la même règle avec fr()."""
    parts = BLOCK_RE.split(html)
    return "".join(p if BLOCK_RE.fullmatch(p) else PUNCT_RE.sub("\u00a0\\1", p) for p in parts)


def render(m: Metrics | None = None) -> str:
    m = m or load()
    html = TEMPLATE.read_text(encoding="utf-8")
    missing = set(KEY_RE.findall(html)) - set(m.txt)
    if missing:
        raise KeyError(f"clés inconnues dans le gabarit : {sorted(missing)}")
    # Espace fine insécable entre chiffres (« 8 260 ») : l'espace insécable normale est trop large
    # en police à chasse fixe.
    html = KEY_RE.sub(lambda g: escape(THIN_RE.sub("\u202f", m.txt[g.group(1)])), html)
    html = french_spacing(html)
    data = json.dumps(site_data(m), ensure_ascii=False, separators=(",", ":"))
    data = data.replace("</", "<\\/")  # jamais de </script> dans le JSON
    if "/*@@DATA@@*/null" not in html:
        raise ValueError("emplacement /*@@DATA@@*/null introuvable dans le gabarit")
    return html.replace("/*@@DATA@@*/null", data)


def main() -> None:
    OUT.write_text(render(), encoding="utf-8")
    print(f"écrit : {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} Ko)")


if __name__ == "__main__":
    main()
