"""Vitrine docs/index.html, générée depuis les résultats (aucun chiffre tapé à la main).

Gabarit : src/investagents/report/site_template.html.
- `{{clé}}` est remplacé par `metrics.load().txt[clé]` (chiffre déjà mis en forme en français) ;
- `/*@@DATA@@*/null` est remplacé par un objet JSON avec les données des graphiques : comptes du
  recensement (nuage de points), écarts appariés, coffre-fort, frontière α, extrait de dossier.

Le replay du débat vient des sorties du comité (experiments/blocC/kaggle_run1/results.jsonl) :
phrases citées par les agents (déjà vérifiées mot pour mot par citations.py), arguments Pour /
Contre et notes du Juge, pour 5 projets du test choisis par une règle (replay_keys). Les projets
sont désignés par leur clé anonyme (C0008...), jamais par leur nom.

Lancer : `uv run python -m investagents.report.site` (aussi appelé par report.build).
"""

from __future__ import annotations

import csv
import json
import re
import unicodedata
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

# Replay du débat : 5 vrais projets du TEST, choisis par une RÈGLE fixée avant de regarder leur
# issue (pas à la main). Filtres sur tout ce qui est affiché (arguments, phrases citées, notes) :
# - débat complet (10 arguments) et notes du Juge ; toutes les citations validées ;
# - aucun nom ni adjectif de pays (liste du bloc E, accents et apostrophes normalisés) ;
# - aucune ville d'au moins 300 000 habitants (GeoNames, via geonamescache) ;
# - aucun code pays ISO à 3 lettres, ni DRC / PRC / UAE / USA, ni sigle « GoX » (gouvernement) ;
# - aucun caractère illisible ; au plus une paire Pour / Contre qui cite les mêmes phrases.
# On garde, dans l'ordre de l'échantillon, les 4 premiers succès et le premier échec (proche du
# taux d'échec réel). Constat : un seul échec du test passe ces filtres d'identité (le masquage
# laisse beaucoup de lieux et de sigles, limites 5 et 10).
REPLAY_N = {0: 4, 1: 1}  # succès, échecs
CITY_MIN_POP = 300_000
EXTRA_SIGLES = {"DRC", "PRC", "UAE", "USA"}
COUNTRY_TERMS = "experiments/blocE/country_terms.json"
SAMPLE_C = "experiments/blocC/sample.csv"
OUTCOME_FR = {
    "Highly Satisfactory": "très satisfaisant", "Satisfactory": "satisfaisant",
    "Moderately Satisfactory": "plutôt satisfaisant",
    "Moderately Unsatisfactory": "plutôt insatisfaisant", "Unsatisfactory": "insatisfaisant",
    "Highly Unsatisfactory": "très insatisfaisant",
}  # fmt: skip
SECTOR_FR = {
    "Environment, Natural Resources & the Blue Economy": "environnement et ressources naturelles",
    "Education": "éducation", "Water": "eau", "Energy": "énergie",
    "Social Policy": "protection sociale",
    "Macroeconomics, Trade and Investment": "macroéconomie et commerce",
    "Urban, Subnational Finance, Tourism, and Disaster Management": "urbain et collectivités",
    "Poverty and Equity": "pauvreté et équité", "Governance": "gouvernance",
}  # fmt: skip


def _committee_records() -> dict:
    recs = {}
    with (ROOT / RUN_C).open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                recs[r["key"]] = r  # dernière version par projet, comme committee_run/analyze.py
    return recs


def _sample_rows() -> dict:
    with (ROOT / SAMPLE_C).open(encoding="utf-8") as fh:
        return {r["key"]: r for r in csv.DictReader(fh)}


def _norm(text: str) -> str:
    """Minuscules, sans accents ; apostrophe typographique normalisée d'abord."""
    text = text.replace(chr(0x2019), "'")
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def replay_keys() -> list[str]:
    """Les 5 projets du replay, selon la règle ci-dessus."""
    terms = json.loads((ROOT / COUNTRY_TERMS).read_text(encoding="utf-8"))["phrases"]
    phrases = sorted({_norm(t) for t in terms if len(t) > 3}, key=len, reverse=True)
    country = re.compile(r"\b(" + "|".join(re.escape(t) for t in phrases) + r")\b")
    import geonamescache  # données GeoNames CC BY 4.0, déjà utilisées par agents/masking.py

    gc = geonamescache.GeonamesCache()
    cities = {c["name"] for c in gc.get_cities().values()
              if c["population"] >= CITY_MIN_POP and len(c["name"]) >= 4}  # fmt: skip
    by_len = sorted(cities, key=len, reverse=True)
    city = re.compile(r"\b(" + "|".join(map(re.escape, by_len)) + r")\b")
    codes = {c["iso3"] for c in gc.get_countries().values()} | EXTRA_SIGLES
    sigle = re.compile(r"(?<![A-Za-z])(" + "|".join(sorted(codes)) + r"|G[Oo][A-Z])(?![A-Za-z])")
    recs, rows = _committee_records(), _sample_rows()
    want, keys = dict(REPLAY_N), []
    for k in sorted(recs, key=lambda k: int(rows[k]["order"])):
        r = recs[k]
        if r["split"] != "test" or not r.get("judge") or not r.get("debate"):
            continue
        shown = json.dumps([r["debate"], r["citations"], r["judge"]], ensure_ascii=False)
        if country.search(_norm(shown)) or city.search(shown) or sigle.search(shown):
            continue
        if "\ufffd" in shown:
            continue
        if not all(c["valid"] for c in r["citations"]):
            continue
        ids = {(a["criterion"], a["stance"]): a["sentence_ids"] for a in r["debate"]["arguments"]}
        crits = {c for c, _ in ids}
        if len(ids) != 10 or sum(ids[(c, "pro")] == ids[(c, "contra")] for c in crits) > 1:
            continue
        y = int(rows[k]["y_fail"])
        if want.get(y, 0) > 0:
            want[y] -= 1
            keys.append(k)
        if not any(want.values()):
            return keys
    raise ValueError("pas assez de projets pour le replay")


def excerpt(key: str, recs: dict | None = None, rows: dict | None = None) -> dict:
    """Débat enregistré d'un projet : phrases citées, arguments, notes du Juge, issue réelle."""
    r = (recs or _committee_records())[key]
    row = (rows or _sample_rows())[key]
    cits = {(c["criterion"], c["stance"]): c for c in r["citations"]}
    sentences: dict[int, str] = {}
    args = []
    for a in r["debate"]["arguments"]:
        c = cits[(a["criterion"], a["stance"])]
        if c["sentence_ids"] != a["sentence_ids"] or not c["valid"]:
            raise ValueError(f"citation non vérifiée : {key} {a['criterion']} {a['stance']}")
        sentences.update(zip(c["sentence_ids"], c["cited_text"], strict=True))
        args.append({"criterion": a["criterion"], "label": CRITERIA_FR[a["criterion"]],
                     "stance": a["stance"], "claim": a["claim"],
                     "ids": a["sentence_ids"], "valid": c["valid"]})  # fmt: skip
    order = list(CRITERIA_FR)
    args.sort(key=lambda a: (order.index(a["criterion"]), a["stance"] != "pro"))
    return {
        "key": key,
        "split": r["split"],
        "sector": SECTOR_FR.get(row["global_practice"], row["global_practice"]),
        "approval_fy": int(row["approval_fy"]),
        "failure": int(row["y_fail"]),
        "outcome_fr": OUTCOME_FR[row["outcome"]],
        "sentences": [{"id": i, "text": sentences[i]} for i in sorted(sentences)],
        "arguments": args,
        "scores": {s["criterion"]: s["score"] for s in r["judge"]["scores"]},
        "n_valid": sum(c["valid"] for c in r["citations"]),
        "n_citations": len(r["citations"]),
    }


def replay() -> list[dict]:
    recs, rows = _committee_records(), _sample_rows()
    return [excerpt(k, recs, rows) for k in replay_keys()]


def site_data(m: Metrics) -> dict:
    v = m.raw
    return {
        "census": v["site_rows"],
        "diffs": chart_diffs(m),
        "vault": {"test": v["roc_m1"], "vault": v["roc_vault_m1"]},
        "frontier": chart_frontier_portfolios(m),
        "replay": replay(),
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
