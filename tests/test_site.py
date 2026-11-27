"""Vitrine docs/index.html : chiffres vérifiés, liens valides, page légère et sans traqueur.

1. La page est à jour : la régénérer depuis les JSON donne exactement le fichier versionné.
2. Aucun chiffre tapé à la main : le texte visible du gabarit ne contient que des chiffres de la
   liste blanche (années du découpage, numéro du sujet...) ; tous les autres viennent de {{clés}}.
3. Contrôle indépendant : les données des graphiques sont relues ici dans les JSON, sans metrics.py.
4. L'extrait de dossier : chaque phrase citée est celle des sorties du comité, citation validée.
5. Honnêteté : pas de « p ≤ 0,001 », pas de « les agents prédisent mieux ».
6. Liens internes valides, aucune ressource externe chargée, poids < 1,5 Mo.
"""

import json
import re
from html.parser import HTMLParser

import pytest

from investagents.report import site
from investagents.report.metrics import ROOT, load

INDEX = ROOT / "docs" / "index.html"


def j(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def page_data() -> dict:
    html = INDEX.read_text(encoding="utf-8")
    raw = re.search(r"const DATA = (\{.*?\});\n", html, re.S).group(1)
    return json.loads(raw.replace("<\\/", "</"))


class _Text(HTMLParser):
    """Texte visible (hors <style> et <script>) et attributs href / src."""

    def __init__(self):
        super().__init__()
        self.text, self.href, self.src, self.ids, self._skip = [], [], [], set(), 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("style", "script"):
            self._skip += 1
            if a.get("src"):
                self.src.append(a["src"])
        if a.get("href"):
            self.href.append(a["href"])
        if a.get("id"):
            self.ids.add(a["id"])
        for k in ("src", "srcset"):
            if a.get(k) and tag != "script":
                self.src.append(a[k])
        if a.get("aria-label"):
            self.text.append(a["aria-label"])

    def handle_endtag(self, tag):
        if tag in ("style", "script"):
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.text.append(data)


def parse(html: str) -> _Text:
    p = _Text()
    p.feed(html)
    return p


def test_index_is_up_to_date():
    assert INDEX.read_text(encoding="utf-8") == site.render(load()), (
        "relancer `uv run python -m investagents.report.site`"
    )


def test_template_keys_exist():
    keys = set(site.KEY_RE.findall(site.TEMPLATE.read_text(encoding="utf-8")))
    assert keys, "aucune clé dans le gabarit"
    assert keys <= set(load().txt)


# Chiffres autorisés en dur dans le texte visible : définitions du protocole, pas des résultats.
ALLOWED_NUMBERS = {
    "10",  # sujet n°10
    "2",  # « en phase 2 » (numéro de phase du projet)
    "5",  # 5 critères
    "19",  # 19 facteurs de risque (grille du bloc D)
    "2007", "2008", "2011", "2012", "2017", "2025",  # découpage temporel et coffre-fort
    "0,5",  # AUC-ROC du hasard (définition)
    "25",  # budget = 25 % de la cohorte, plafond 25 % par pays (fixés à l'avance)
    "95",  # niveau des intervalles de confiance
    "1", "0,75", "0,25", "0",  # valeurs de α fixées à l'avance
    "7B", "2.5",  # Qwen2.5 7B
    "4.0", "1.0", "2.0",  # licences CC BY 4.0, ODbL 1.0, Apache 2.0
}  # fmt: skip


def test_no_hand_typed_numbers_in_template():
    text = " ".join(parse(site.TEMPLATE.read_text(encoding="utf-8")).text)
    text = site.KEY_RE.sub(" ", text)
    found = set(re.findall(r"\d+(?:[.,]\d+)?B?", text))
    extra = found - ALLOWED_NUMBERS
    assert not extra, f"chiffres tapés à la main dans le gabarit : {sorted(extra)}"


def test_census_points_match_feasibility():
    c = j("experiments/site/census.json")
    rows = page_data()["census"]
    assert rows == c["rows"]
    n = sum(r["n"] for r in rows)
    n_fail = sum(r["n"] for r in rows if r["failure"] == 1)
    feas = (ROOT / "reports" / "faisabilite.md").read_text(encoding="utf-8")
    assert f"{n:,}".replace(",", " ") in feas and n == 8260
    assert f"{n_fail:,}".replace(",", " ") in feas and n_fail == 2210


def test_chart_data_match_json():
    d = page_data()
    p2, v = j("experiments/phase2/results.json"), j("experiments/vault/results.json")
    assert d["vault"]["test"] == p2["test_full"]["M1"]["auc_roc"]
    assert d["vault"]["vault"] == v["all"]["models"]["M1"]["ci"]["auc_roc"]
    d6 = j("experiments/blocD/m6_results.json")["diffs"]["m6 - texte"]["auc_pr"]
    row = next(r for r in d["diffs"] if r["label"] == "M6 − texte")
    assert (row["value"], row["lo"], row["hi"]) == (d6["value"], d6["ci_low"], d6["ci_high"])
    bc = j("experiments/blocC/models_results.json")["diffs"]["m3 - m0"]["auc_pr"]
    row = next(r for r in d["diffs"] if r["label"] == "M3 − M0")
    assert (row["value"], row["lo"], row["hi"]) == (bc["value"], bc["ci_low"], bc["ci_high"])
    ft = j("experiments/blocC/frontier_test.json")
    assert [a["keys"] for a in d["frontier"]["alphas"]] == [r["keys"] for r in ft["frontier"]]
    assert [a["success"] for a in d["frontier"]["alphas"]] == [
        r["count_share_satisfactory"] for r in ft["frontier"]
    ]
    assert len(d["frontier"]["pool"]) == ft["n_pool"]
    # issue réelle de chaque projet du pool : relue dans l'échantillon du comité
    import csv

    with (ROOT / "experiments/blocC/sample.csv").open(encoding="utf-8") as fh:
        fail = {r["key"]: int(r["y_fail"]) for r in csv.DictReader(fh)}
    assert all(fail[k] == y for k, y, _ in d["frontier"]["pool"])


def test_excerpt_quotes_are_verified_committee_citations():
    ex = page_data()["excerpt"]
    recs = {}
    for line in (ROOT / "experiments/blocC/kaggle_run1/results.jsonl").open(encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            recs[r["key"]] = r
    r = recs[ex["key"]]
    assert r["split"] == "test"
    cited = {}
    for c in r["citations"]:
        assert c["valid"]
        cited.update(zip(c["sentence_ids"], c["cited_text"], strict=True))
    for s in ex["sentences"]:
        assert cited[s["id"]] == s["text"]
    claims = {(a["criterion"], a["stance"]): a for a in r["debate"]["arguments"]}
    for a in ex["arguments"]:
        assert claims[(a["criterion"], a["stance"])]["claim"] == a["claim"]
        assert set(a["ids"]) <= {s["id"] for s in ex["sentences"]}
    # pas de nom de projet dans la page
    import csv

    with (ROOT / "experiments/blocC/sample.csv").open(encoding="utf-8") as fh:
        row = next(x for x in csv.DictReader(fh) if x["key"] == ex["key"])
    html = INDEX.read_text(encoding="utf-8")
    assert row["project_name"] not in html and row["project_id"] not in html


@pytest.mark.parametrize(
    "bad",
    ["p ≤", "p = 0", "p=0", "prédisent mieux", "prédit mieux", "prédire mieux", "gemini", "openai"],
)
def test_honest_wording(bad):
    text = " ".join(parse(INDEX.read_text(encoding="utf-8")).text).lower()
    assert bad.lower() not in text


def test_links_and_resources():
    html = INDEX.read_text(encoding="utf-8")
    p = parse(html)
    for h in p.href:
        if h.startswith("#"):
            assert h == "#" or h[1:] in p.ids, f"ancre morte : {h}"
        elif not h.startswith("https://"):
            path, _, frag = h.partition("#")
            target = ROOT / "docs" / path
            assert target.exists(), f"fichier absent : {h}"
            if frag:
                assert f'id="{frag}"' in target.read_text(encoding="utf-8"), f"ancre morte : {h}"
    # aucune ressource externe chargée (pas de police, script ni image tiers : pas de traqueur)
    assert not [s for s in p.src if s.startswith(("http:", "https:", "//"))]
    assert not re.search(r"@import|url\(\s*['\"]?https?:", html)
    assert "fetch(" not in html and "XMLHttpRequest" not in html
    assert INDEX.stat().st_size < 1.5 * 1024 * 1024


@pytest.mark.network
def test_external_links_respond():
    import urllib.request

    html = INDEX.read_text(encoding="utf-8")
    urls = set(re.findall(r'https://[^"\s<>`]+', html)) - {"https://"}
    assert urls
    for u in sorted(urls):
        req = urllib.request.Request(u, method="GET", headers={"User-Agent": "investagents-tests"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            assert resp.status < 400, u
