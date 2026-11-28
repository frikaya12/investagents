"""Tests de fumée de la démo : chaque page s'exécute sans exception (sans navigateur), et les
chiffres affichés sont ceux des JSON de résultats (via report/metrics.py)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from investagents.report.metrics import load, num

APP = Path(__file__).resolve().parents[1] / "src" / "investagents" / "app" / "streamlit_app.py"
PAGES = ["accueil", "fiche", "resultats", "fonctionnement", "decision", "agents", "limites",
         "glossaire"]  # fmt: skip


def run_page(page: str) -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=240).run()
    if page != "accueil":
        at.switch_page(f"views/{page}.py").run()
    return at


@pytest.mark.parametrize("page", PAGES)
def test_page_runs(page):
    at = run_page(page)
    assert not at.exception, at.exception
    assert at.title, "chaque page a un titre"


def _home_text(at) -> str:
    return " ".join(md.value for md in at.markdown)


def test_home_numbers_come_from_results():
    """Le hero de l'accueil montre les trois grands chiffres, chacun avec le hasard de son
    échantillon, tous lus dans les JSON (espaces fines insécables comme à l'écran)."""
    from investagents.app.ui import thin

    m = load()
    t, r = m.txt, m.raw
    marker = '<section class="ia-hero"'
    hero = next(md.value for md in run_page("accueil").markdown if marker in md.value)
    for value in (num(r["m1t_aucpr"]["value"]), t["base_test_text"],
                  num(r["c_m3_aucpr"]["value"]), t["c_base"],
                  t["pf25_random"], t["com_quotes_pct"]):  # fmt: skip
        assert thin(value) in hero, value
    big = thin(t["pf25_share"]).replace(chr(0x202F) + "%", '<span class="pct">%</span>')
    assert big in hero  # grand chiffre du portefeuille, « % » mis en forme à part
    assert "p ≤" not in hero and "prédisent mieux" not in hero


def test_results_page_shows_vault():
    t = load().txt
    at = run_page("resultats")
    values = [mt.value for mt in at.metric]
    assert num(load().raw["vault_m1_aucroc"]["value"]) in values  # 0,509 bien visible
    assert t["ece_after"] in values


def test_fiche_replay_is_on_the_page_and_safe():
    """La fiche insère le replay (st.html) : mention « enregistré », boutons, données du projet ;
    le script ne contient aucun « < » suivi d'une lettre (sinon DOMPurify le supprime)."""
    import re

    at = run_page("fiche")
    assert not at.exception
    bodies = [h.proto.body for h in at.get("html")]
    replay = next(b for b in bodies if 'class="rp"' in b)
    for words in ("Relecture d'un débat enregistré, pas un appel en direct.", "Lancer le débat",
                  "Révéler l'issue réelle", "citations vérifiées par Python"):  # fmt: skip
        assert words in replay
    script = re.search(r"<script>(.*?)</script>", replay, re.S).group(1)
    assert not re.search(r"<[/A-Za-z!]", script)
    assert "__DATA__" not in replay and "__ROOT__" not in replay


def test_replay_payload_matches_committee_outputs():
    """Données du replay : phrases et arguments identiques aux sorties du comité, issue cachée
    dans les données (révélée seulement au clic)."""
    from investagents.app.project_sheet import load_all, replay_payload
    from investagents.report.metrics import CRITERIA_FR

    recs, meta = load_all()
    for _, row in meta[meta.split == "valid"].head(20).iterrows():
        rec, p = recs[row.key], replay_payload(recs[row.key], row, CRITERIA_FR)
        cited = {}
        for c in rec["citations"]:
            cited.update(zip(c["sentence_ids"], c["cited_text"], strict=False))
        assert all(cited[s["id"]] == s["text"] for s in p["sentences"])
        claims = {(a["criterion"], a["stance"]): a["claim"] for a in rec["debate"]["arguments"]}
        assert {(a["criterion"], a["stance"]): a["claim"] for a in p["arguments"]} == claims
        assert p["n_valid"] == sum(bool(c.get("valid")) for c in rec["citations"])
        assert p["failure"] == int(row.y_fail)


def test_decision_slider_updates_portfolio():
    at = run_page("decision")
    before = [mt.value for mt in at.metric]
    at.slider[0].set_value(0.0).run()
    assert not at.exception
    assert [mt.value for mt in at.metric] != before


def test_decision_matches_frozen_frontier():
    """À poids égaux et 25 % du budget, la démo retrouve les points de la frontière α figée."""
    import json

    from investagents.selection.frontier import combined_score, load_pool, select

    root = APP.parents[3]
    pool = load_pool("valid", root / "experiments/blocC/scores.parquet",
                     root / "experiments/mvp/predictions.parquet")  # fmt: skip
    fr = json.loads((root / "experiments/blocC/frontier_valid.json").read_text(encoding="utf-8"))
    for point in fr["frontier"]:
        chosen = select(pool, combined_score(pool, point["alpha"]), 0.25)
        if point["alpha"] > 0:  # solution unique : identique sur toutes les plateformes
            assert len(chosen) == point["n_projects"]
            assert abs(chosen.success.mean() - point["count_share_satisfactory"]) < 1e-12
        else:  # α = 0 : notes entières, portefeuilles ex aequo ; le solveur en choisit un selon
            # la plateforme (Windows : figé ; Linux : peut différer d'un projet, limite écrite)
            assert abs(len(chosen) - point["n_projects"]) <= 1


def test_project_sheet_content():
    from investagents.app.project_sheet import load_all, sheet

    recs, meta = load_all()
    row = meta.iloc[0]
    s = sheet(recs[row.key], row)
    assert 0 < s["p_success"] < 1
    assert len(s["scores"]) == 5 and len(s["arguments"]) == 10
    assert {a["stance"] for a in s["arguments"]} == {"pro", "contra"}
    assert all(a["cited"] for a in s["arguments"] if a["citation_valid"])


def test_random_draws_reproduce_frozen_results():
    """Les tirages de l'histogramme redonnent exactement la moyenne et les quantiles figés."""
    import json

    import numpy as np

    root = APP.parents[3]
    rd = json.loads((root / "experiments/demo/random_draws.json").read_text(encoding="utf-8"))
    frozen = next(r for r in json.loads((root / "experiments/blocA/objective_test.json")
                                        .read_text(encoding="utf-8"))["results"]
                  if r["budget"] == 0.25)["random"]["count_share_satisfactory"]  # fmt: skip
    d = np.array(rd["count_share"])
    assert abs(d.mean() - frozen["mean"]) < 1e-6
    assert abs(np.percentile(d, 2.5) - frozen["p2_5"]) < 1e-6


def test_calibration_ece_matches_results():
    import json

    import pandas as pd

    from investagents.ml.calibration import ece

    root = APP.parents[3]
    d = pd.read_parquet(root / "experiments/blocB/test_predictions.parquet")
    bb = json.loads((root / "experiments/blocB/results.json").read_text(encoding="utf-8"))
    assert abs(ece(d.y_fail, d.p_fail_m1_text) - bb["models"]["m1_text"]["ece_after"]) < 1e-12


def test_home_shows_fragility_and_real_failure_rate():
    from investagents.app.ui import thin

    t = load().txt
    texts = _home_text(run_page("accueil"))
    assert "Fragile" in texts and thin(t["bt_text"]) in texts  # 80,5 % sur un pool voisin
    assert thin(t["fail_census"]) in texts and "un sur quatre" not in texts


def test_limits_page_shows_identical_citations():
    t = load().txt
    at = run_page("limites")
    texts = " ".join(md.value for md in at.markdown)
    expected = f"({t['ident_cit_n']} sur {t['ident_cit_total']})"
    assert " ".join(expected.split()) in " ".join(texts.split())


def test_results_page_shows_bloc_e_and_roc():
    m = load()
    at = run_page("resultats")
    values = [mt.value for mt in at.metric]
    assert num(m.raw["e_nc_aucpr"]["value"]) in values  # 0,295 sans noms de pays
    assert num(m.raw["e_orig_aucpr"]["value"]) in values  # 0,297
    assert m.txt["roc_max"] in " ".join(md.value for md in at.markdown)


def test_limits_page_shows_limits_9_to_11():
    t = load().txt
    at = run_page("limites")
    texts = " ".join(" ".join(md.value for md in at.markdown).split())
    for words in ("débat parfois creux", "Information géographique résiduelle",
                  "Variables de secteur et variables non utilisées"):  # fmt: skip
        assert words in texts
    assert " ".join(t["sec_missing_old"].split()) in texts


def test_decision_cards_show_entering_and_leaving_projects():
    """Bouger α recompose le portefeuille : les cartes qui entrent et sortent sont comptées, et la
    mention « Fragile » (pool voisin) est affichée avec le chiffre lu dans les JSON."""
    import re

    t = load().txt
    at = run_page("decision")
    first = " ".join(md.value for md in at.markdown)
    assert "vient d'entrer (0)" in first
    assert any("Fragile" in c.value and t["bt_text"] in c.value for c in at.caption)
    at.slider[0].set_value(0.2).run()
    assert not at.exception
    page = " ".join(md.value for md in at.markdown)
    n_in = int(re.search(r"vient d'entrer \((\d+)\)", page).group(1))
    n_out = int(re.search(r"vient de sortir \((\d+)\)", page).group(1))
    assert n_in > 0 and n_out > 0
    assert page.count('class="dc in') == n_in and page.count('class="dc out') == n_out


def test_results_page_says_m7_does_not_beat_text():
    """Phrase M7 : AUC-ROC au-dessus de 0,5, mais pas mieux que le texte seul (écart apparié qui
    contient zéro, lu dans les JSON)."""
    t = load().txt
    texts = " ".join(md.value for md in run_page("resultats").markdown)
    assert "M7 en fait partie, mais il ne bat pas le texte seul" in texts
    assert t["m7_minus_text"] in texts and "qui contient zéro" in texts
