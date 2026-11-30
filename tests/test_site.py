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
from pathlib import Path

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


def _committee():
    recs = {}
    for line in (ROOT / "experiments/blocC/kaggle_run1/results.jsonl").open(encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            recs[r["key"]] = r
    return recs


def test_replay_quotes_are_verified_committee_citations():
    """Replay : chaque phrase, chaque argument, chaque note est celle des sorties du comité."""
    import csv

    recs = _committee()
    with (ROOT / "experiments/blocC/sample.csv").open(encoding="utf-8") as fh:
        rows = {x["key"]: x for x in csv.DictReader(fh)}
    html = INDEX.read_text(encoding="utf-8")
    replay = page_data()["replay"]
    assert len(replay) == 5
    for ex in replay:
        r = recs[ex["key"]]
        assert r["split"] == "test"
        cited = {}
        for c in r["citations"]:
            assert c["valid"]
            cited.update(zip(c["sentence_ids"], c["cited_text"], strict=True))
        for s in ex["sentences"]:
            assert cited[s["id"]] == s["text"]
        claims = {(a["criterion"], a["stance"]): a for a in r["debate"]["arguments"]}
        assert len(ex["arguments"]) == len(claims) == 10
        for a in ex["arguments"]:
            assert claims[(a["criterion"], a["stance"])]["claim"] == a["claim"]
            assert claims[(a["criterion"], a["stance"])]["sentence_ids"] == a["ids"]
        assert ex["scores"] == {s["criterion"]: s["score"] for s in r["judge"]["scores"]}
        assert (ex["n_valid"], ex["n_citations"]) == (len(r["citations"]), len(r["citations"]))
        row = rows[ex["key"]]
        assert ex["failure"] == int(row["y_fail"])
        assert row["project_name"] not in html and row["project_id"] not in html
    assert "Relecture d'un débat enregistré, pas un appel en direct." in html


def test_replay_selection_follows_the_rule():
    """Les 5 projets sont ceux de la règle (4 premiers succès, premier échec du test qui passent
    les filtres), recalculée ici indépendamment de site.py. Vérifie aussi la phrase de la page :
    un seul échec du test passe les filtres d'identité."""
    import csv
    import unicodedata

    import geonamescache

    def norm(t):
        t = t.replace(chr(0x2019), "'")
        return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()

    words = sorted({norm(t) for t in j("experiments/blocE/country_terms.json")["phrases"]
                    if len(t) > 3}, key=len, reverse=True)  # fmt: skip
    country = re.compile(r"\b(" + "|".join(map(re.escape, words)) + r")\b")
    gc = geonamescache.GeonamesCache()
    big = {c["name"] for c in gc.get_cities().values()
           if c["population"] >= 300_000 and len(c["name"]) >= 4}  # fmt: skip
    cities = sorted(big, key=len, reverse=True)
    city = re.compile(r"\b(" + "|".join(map(re.escape, cities)) + r")\b")
    codes = sorted({c["iso3"] for c in gc.get_countries().values()} | {"DRC", "PRC", "UAE", "USA"})
    sigle = re.compile(r"(?<![A-Za-z])(" + "|".join(codes) + r"|G[Oo][A-Z])(?![A-Za-z])")
    with (ROOT / "experiments/blocC/sample.csv").open(encoding="utf-8") as fh:
        rows = {x["key"]: x for x in csv.DictReader(fh)}
    recs = _committee()
    passing = []
    for k in sorted(recs, key=lambda k: int(rows[k]["order"])):
        r = recs[k]
        if r["split"] != "test" or not r.get("judge") or not r.get("debate"):
            continue
        shown = json.dumps([r["debate"], r["citations"], r["judge"]], ensure_ascii=False)
        if country.search(norm(shown)) or city.search(shown) or sigle.search(shown):
            continue
        if chr(0xFFFD) in shown or not all(c["valid"] for c in r["citations"]):
            continue
        ids = {(a["criterion"], a["stance"]): a["sentence_ids"] for a in r["debate"]["arguments"]}
        same = sum(ids[(c, "pro")] == ids[(c, "contra")] for c, st in ids if st == "pro")
        if len(ids) != 10 or same > 1:
            continue
        passing.append((k, int(rows[k]["y_fail"])))
    succ = [k for k, y in passing if y == 0][:4]
    fail = [k for k, y in passing if y == 1]
    assert len(fail) == 1, "la page dit « un seul échec du test passe ce filtre »"
    expected = [k for k, _ in passing if k in set(succ) | {fail[0]}]
    assert [p["key"] for p in page_data()["replay"]] == expected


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
    import http.cookiejar
    import urllib.request

    # cookies : Streamlit Cloud met la session en place par redirections avant de servir l'app
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
    )
    html = INDEX.read_text(encoding="utf-8")
    urls = set(re.findall(r'https://[^"\s<>`]+', html)) - {"https://"}
    assert urls
    for u in sorted(urls):
        req = urllib.request.Request(u, method="GET", headers={"User-Agent": "investagents-tests"})
        with opener.open(req, timeout=40) as resp:
            assert resp.status < 400, u


def test_guide_and_aide_memoire_are_generated_and_honest():
    """Guide de démo et aide-mémoire : à jour, clés connues, contenu demandé, pas de formule
    interdite (sauf dans la liste « À ne jamais dire » de l'aide-mémoire). « p ≤ 0,001 » est la
    formule correcte pour le portefeuille (1 000 tirages) : elle est autorisée ici."""
    from investagents.report import build

    m = load()
    for tpl, out, render in ((build.GUIDE_TEMPLATE, build.GUIDE_OUT, build.render_guide),
                             (build.AIDE_TEMPLATE, build.AIDE_OUT, build.render_aide)):  # fmt: skip
        assert build.template_keys(tpl.read_text(encoding="utf-8")) <= set(m.txt)
        assert out.read_text(encoding="utf-8") == render(m), "relancer report.build"
    assert build.AIDE_HTML.read_text(encoding="utf-8") == build.render_aide_html(m)

    guide = build.GUIDE_OUT.read_text(encoding="utf-8")
    for step in ("0–2 min", "2–5 min", "5–10 min", "10–13 min", "13–16 min", "16–18 min"):
        assert step in guide
    assert [int(n) for n in re.findall(r"^\*\*(\d+)\. ", guide, re.M)] == list(range(1, 13))
    assert "uv run streamlit run src/investagents/app/streamlit_app.py" in guide
    assert "pas un appel en direct" in guide
    for path in ("docs/captures", "reports/rapport_final.pdf", "docs/index.html"):
        assert path in guide and (ROOT / path).exists()

    aide = build.AIDE_OUT.read_text(encoding="utf-8")
    before, _, never = aide.partition("## À ne jamais dire")
    assert never, "section « À ne jamais dire » absente"
    assert "prédisent mieux" not in before
    assert len(re.findall(r"^\| [1-5] \|", before, re.M)) == 5  # les 5 chiffres
    for low_text in (guide.lower(), before.lower()):
        assert "prédisent mieux" not in low_text and "prédit mieux" not in low_text


def test_video_script_is_generated_timed_and_aligned():
    """Script vidéo : à jour, les 16 diapositives dans l'ordre, la démo page par page avec les
    clics, une durée totale de 15 à 20 minutes, aucune formule interdite."""
    from investagents.report import build

    m = load()
    assert build.template_keys(build.SCRIPT_TEMPLATE.read_text(encoding="utf-8")) <= set(m.txt)
    text = build.SCRIPT_OUT.read_text(encoding="utf-8")
    assert text == build.render_script(m), "relancer report.build"
    slides = [int(n) for n in re.findall(r"· Diapositive (\d+),", text)]
    assert slides == list(range(1, 17))
    pages = ("Page Accueil", "Page Fiche projet", "Page Résultats", "Page Décision multicritère")
    for page in pages:
        assert page in text
    for click in ("« Lancer le débat »", "« tout afficher »", "« Révéler l'issue réelle »",
                  "« Mode présentation »", "« Suivante ▶ »"):  # fmt: skip
        assert click in text
    assert "pas un appel en direct" in text
    ends = [int(a) * 60 + int(b) for a, b in re.findall(r"– (\d+):(\d\d)", text)]
    assert 15 * 60 <= max(ends) <= 20 * 60
    assert "p ≤" not in text and "prédisent mieux" not in text.replace("ne prédisent pas mieux", "")


def test_slide_speech_is_generated_ordered_and_timed():
    """docs/speech_diapositives.md : à jour, les 16 titres dans l'ordre exact du pptx, 4 à 8
    phrases par diapositive, une transition (sauf la dernière), 12 à 13 minutes au total."""
    from pptx import Presentation

    from investagents.report import build

    m = load()
    template = build.SPEECH_TEMPLATE.read_text(encoding="utf-8")
    assert build.template_keys(template) <= set(m.txt)
    text = build.SPEECH_OUT.read_text(encoding="utf-8")
    assert text == build.render_speech(m), "relancer report.build"
    sections = build.speech_sections(text)
    assert [h.split(" · ")[0] for h, _ in sections] == [f"Diapositive {i}" for i in range(1, 17)]
    deck = Presentation(str(ROOT / "reports" / "presentation.pptx"))
    deck_text = [" ".join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame)
                 for s in deck.slides]  # fmt: skip
    for (head, body), slide_text in zip(sections, deck_text, strict=True):
        title = head.split(" · ", 1)[1]
        assert title.lower() in " ".join(slide_text.split()).lower(), title
        n = len(re.findall(r"[.?!](?=\s|$)", body))
        assert 4 <= n <= 8, (head, n)
    for _, body in sections[:-1]:  # transition : la dernière phrase annonce la suite
        last = re.split(r"(?<=[.?!])\s", body)[-1].lower()
        assert any(w in last for w in ("voici", "voyons", "passons", "reste", "venons", "il faut",
                                       "il restait", "je commence", "je termine", "je vais",
                                       "commence par", "pour cela")), last  # fmt: skip
    total = sum(build.speech_seconds(b) for _, b in sections)
    assert 12 * 60 <= total <= 13 * 60, total
    low = text.lower()
    assert "p ≤" not in text and "prédisent mieux" not in low.replace("ne prédisent pas mieux", "")


def test_data_description_is_generated_and_complete():
    """docs/donnees.md : à jour, chaque source avec lien, licence et date, traitements,
    versionnement, et des commandes de téléchargement qui existent dans le code."""
    from investagents.report import build

    m = load()
    assert build.template_keys(build.DONNEES_TEMPLATE.read_text(encoding="utf-8")) <= set(m.txt)
    text = build.DONNEES_OUT.read_text(encoding="utf-8")
    assert text == build.render_donnees(m), "relancer report.build"
    for word in ("IEG", "Projects API", "IDA", "IBRD", "World Development Indicators",
                 "Documents & Reports API", "GeoNames", "mledoze", "CC BY 4.0", "ODbL",
                 "leakage.py", "masking.py", "split.py", "features.py", ".gitignore",
                 "Ce qui est versionné"):  # fmt: skip
        assert word in text, word
    for mod in re.findall(r"python -m (investagents[\w.]+)", text):
        path = ROOT / "src" / Path(*mod.split("."))
        assert path.with_suffix(".py").exists(), mod
    assert re.findall(r"\| (\d{4}-\d{2}-\d{2})", text), "dates de téléchargement"


DEMO_URL = "https://investagents.streamlit.app"


def test_demo_url_is_everywhere():
    """L'adresse de la démo en ligne est dans la vitrine, le README, le rapport, le guide et le
    script ; la formule « bientôt en ligne » a disparu."""
    html = INDEX.read_text(encoding="utf-8")
    assert f'demo: "{DEMO_URL}"' in html
    assert f'id="demo-link" href="{DEMO_URL}"' in html
    assert f'id="demo-end" href="{DEMO_URL}"' in html
    for rel in ("README.md", "reports/rapport_final.md", "docs/rapport.html",
                "docs/guide_demo.md", "docs/script_video.md"):  # fmt: skip
        assert DEMO_URL in (ROOT / rel).read_text(encoding="utf-8"), rel
    for rel in ("docs/index.html", "README.md", "docs/guide_demo.md",
                "src/investagents/report/site_template.html"):  # fmt: skip
        assert "bientôt en ligne" not in (ROOT / rel).read_text(encoding="utf-8").lower(), rel
