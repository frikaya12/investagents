"""Présentation de soutenance (reports/presentation.pptx) : à jour, notes partout, chiffres lus
dans les JSON."""

import pytest

pptx = pytest.importorskip("pptx")  # dépendance de développement
pytest.importorskip("matplotlib")

from investagents.report import presentation  # noqa: E402
from investagents.report.metrics import load, num  # noqa: E402


def slide_texts(path):
    deck = pptx.Presentation(str(path))
    out = []
    for s in deck.slides:
        text = " ".join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame)
        out.append((text, s.notes_slide.notes_text_frame.text))
    return out


def test_presentation_is_up_to_date(tmp_path):
    fresh = presentation.build(out=tmp_path / "deck.pptx", fig_dir=tmp_path / "fig")
    assert slide_texts(presentation.OUT) == slide_texts(fresh), (
        "relancer `uv run python -m investagents.report.presentation`"
    )


def test_presentation_structure_and_numbers():
    slides = slide_texts(presentation.OUT)
    assert 14 <= len(slides) <= 16
    notes_ok = all(len(notes.split()) >= 30 for _, notes in slides)
    assert notes_ok, "notes d'orateur sur chaque diapositive"
    m = load()
    t, r = m.txt, m.raw
    allt = " ".join(text for text, _ in slides)
    for value in (t["n_exploitable"], num(r["m1t_aucpr"]["value"]), t["base_test_text"],
                  num(r["c_m3_aucpr"]["value"]), t["c_base"], t["com_quotes_pct"],
                  num(r["roc_m1"]["value"]), num(r["roc_vault_m1"]["value"]), t["pf25_share"],
                  t["pf25_random"], t["bt_text"], t["m6_minus_text"].split(" ")[0]):  # fmt: skip
        assert value in allt, value
    low = allt.lower()
    assert "prédisent mieux que le texte" not in low.replace("ne prédisent pas mieux", "")
    for f in presentation.FIGURES:
        assert (presentation.FIG / f"{f}.png").exists()


def test_last_slide_links_to_online_demo():
    """Dernière diapositive : les quatre liens en ligne, dont la démo, sont cliquables."""
    last = pptx.Presentation(str(presentation.OUT)).slides[-1]
    links = [r.hyperlink.address for sh in last.shapes if sh.has_text_frame
             for p in sh.text_frame.paragraphs for r in p.runs if r.hyperlink.address]
    assert links == [presentation.VITRINE, presentation.VITRINE + "rapport.html",
                     presentation.REPO, presentation.DEMO]
