"""Fiche projet : un vrai projet de validation, vu par le ML et par chaque agent.

Moment fort : le replay du débat ENREGISTRÉ (replay.html, inséré par st.html sans iframe) :
arguments qui s'écrivent, traits d'ambre vers les phrases citées, tampon « citations vérifiées »,
bouton « Révéler l'issue réelle ». Aucun appel au LLM. L'issue IEG reste cachée jusqu'au bouton.
"""

import json
import random
import re
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from investagents.app import data, ui
from investagents.app.project_sheet import replay_payload, sheet
from investagents.report.metrics import CRITERIA_FR, FACTOR_FR, pct

FACTOR_LABELS = {**FACTOR_FR, "env_category": "Catégorie environnementale",
                 "first_operation": "Première opération (exclu des modèles)"}  # fmt: skip
VALUE_FR = {"yes": "oui", "no": "non", "high": "élevé", "substantial": "substantiel",
            "moderate": "modéré", "low": "faible", "modest": "modeste"}  # fmt: skip
VERDICT = {"strong": ("argument fort", "pro"), "weak": ("argument faible", "neutral"),
           "unsupported": ("non étayé", "con")}  # fmt: skip

recs, meta = data.committee()
valid = meta[meta.split == "valid"].sort_values("key").reset_index(drop=True)
factors = data.factors_by_project()
cites = data.factor_citations()

st.title("Fiche projet")
ui.intro("Un vrai projet de la Banque mondiale (validation 2008–2011). Rejouez le débat des agents "
         "sur son dossier, puis révélez ce qui s'est réellement passé.")  # fmt: skip


def json_for_script(obj) -> str:
    """JSON à insérer dans un script : « < » échappé (jamais de balise dans les données)."""
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")


SCRIPT_RE = re.compile(r"(<script>)(.*?)(</script>)", re.S)


def safe_script(html: str) -> str:
    """st.html nettoie le HTML avec DOMPurify, qui supprime un script dont le texte ressemble à des
    balises (« <span… » dans les chaînes JavaScript). On écrit donc ces « < » sous la forme
    équivalente « \\x3c », valable dans les chaînes JavaScript."""
    fix = re.compile(r"<(?=[/A-Za-z!])")
    return SCRIPT_RE.sub(lambda g: g.group(1) + fix.sub(r"\\x3c", g.group(2)) + g.group(3), html)


def label(k: str) -> str:
    row = valid.set_index("key").loc[k]
    return f"{k} · {row.country} · {row.global_practice} · {row.approval_fy}"


if "fiche_key" not in st.session_state:
    st.session_state.fiche_key = valid.key.iloc[0]
c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
key = c1.selectbox("Projet (identifiant masqué · pays · secteur · année d'approbation)",
                   valid.key.tolist(), format_func=label, key="fiche_key")  # fmt: skip


def _random_project() -> None:
    st.session_state.fiche_key = random.choice(valid.key.tolist())


c2.button("Un projet au hasard", icon=":material/casino:", width="stretch",
          on_click=_random_project)

row = valid[valid.key == key].iloc[0]
s = sheet(recs[key], row, factors_lookup=factors.get)
scores = {x["criterion"]: x for x in s["scores"]}

amount = f"{s['amount_usd'] / 1e6:,.0f} M USD".replace(",", " ") if s["amount_usd"] else "—"
st.caption(f"Pays : **{s['country']}** · Secteur : **{s['sector']}** · Montant à l'approbation : "
           f"**{amount}** · Ce que les agents ont lu : le dossier d'évaluation, noms masqués.")

# --- 1. Le moment fort : replay du débat enregistré ---
st.subheader("Rejouez le débat des agents", anchor=False)
t = data.metrics().txt
NOTE = (f"Un seul dossier ne prouve rien : sur l'ensemble du test, les notes du Juge ne repèrent "
        f"pas les échecs (AUC-PR {t['c_m3_aucpr']}, hasard {t['c_base']} sur les mêmes "
        f"{t['c_n_test']} projets).")  # fmt: skip
payload = replay_payload(recs[key], row, CRITERIA_FR)
html = (Path(__file__).parents[1] / "replay.html").read_text(encoding="utf-8")
html = (html.replace("__ROOT__", f"rp-{key}")
        .replace("__DATA__", json_for_script(payload))
        .replace("__NOTE__", json_for_script(NOTE)))  # fmt: skip
html = safe_script(html)
st.html(html, unsafe_allow_javascript=True)

# --- 1. ML : jauge ; 2. Juge : radar ---
g1, g2 = st.columns(2)
with g1:
    st.subheader("Ce que dit le machine learning")
    mean_p = float(valid.p_success.mean())
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=100 * s["p_success"],
        number={"suffix": " %", "valueformat": ".0f", "font": {"size": 46}},
        title={"text": "Probabilité de réussite (M1-texte calibré)", "font": {"size": 14}},
        gauge={"axis": {"range": [0, 100], "ticksuffix": " %"}, "bar": {"color": ui.BLUE},
               "bgcolor": ui.INK_BG2, "borderwidth": 0,
               "threshold": {"line": {"color": ui.BONE, "width": 3}, "thickness": 0.8,
                             "value": 100 * mean_p}},
    ))  # fmt: skip
    ui.show(ui.layout(fig, height=290, margin={"l": 30, "r": 30, "t": 60, "b": 10}))
    ui.takeaway(f"Le trait clair est la moyenne des projets de validation ({pct(mean_p, 0)}). Le "
                "modèle classe les projets un peu mieux que le hasard : c'est une tendance, pas "
                "une certitude sur ce projet.")  # fmt: skip
with g2:
    st.subheader("Ce que dit le Juge (5 critères)")
    labels = [CRITERIA_FR[c] for c in data.CRITERIA]
    vals = [scores[c]["score"] for c in data.CRITERIA]
    pool = data.decision_pool()
    avg = [float(pool[c].mean()) for c in data.CRITERIA]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=avg + avg[:1], theta=labels + labels[:1], name="moyenne",
                                  line={"color": ui.GREY, "dash": "dot"}))  # fmt: skip
    fig.add_trace(go.Scatterpolar(r=vals + vals[:1], theta=labels + labels[:1], name="ce projet",
                                  fill="toself", line={"color": ui.BLUE},
                                  fillcolor=ui.BLUE_DIM))  # fmt: skip
    fig.update_layout(polar={"radialaxis": {"range": [0, 10], "tickvals": [0, 5, 10],
                                            "tickfont": {"size": 10}},
                             "bgcolor": "rgba(0,0,0,0)"})  # fmt: skip
    ui.show(ui.layout(fig, height=290, margin={"l": 60, "r": 60, "t": 40, "b": 20}))
    ui.takeaway("Les notes du Juge (sur 10) résument le débat des agents. Elles servent à "
                "expliquer "
                "et à classer selon vos priorités ; elles ne prédisent pas l'échec.")

# --- 3. Le détail par critère (verdict du critique, justification du Juge) ---
detail = st.expander("Le détail par critère : verdict du critique et justification du Juge")
detail.caption("Pour chaque critère, un avocat Pour et un avocat Contre argumentent en citant le "
               "dossier ; un critique juge chaque argument ; le Juge tranche. Textes rédigés en "
               "anglais par le LLM (Qwen2.5 7B via Ollama), comme les dossiers.")  # fmt: skip
tabs = detail.tabs([f"{CRITERIA_FR[c]} · {scores[c]['score']}/10" for c in data.CRITERIA])
for tab, c in zip(tabs, data.CRITERIA, strict=True):
    with tab:
        st.markdown(f"**Le Juge ({scores[c]['score']}/10) :** {scores[c]['justification']}")
        pair = [x for x in s["arguments"] if x["criterion"] == c]
        if len(pair) == 2 and pair[0]["cited"] == pair[1]["cited"]:
            st.info(f"Les deux avocats citent ici les mêmes phrases (cas de "
                    f"{pct(data.identical_citation_share(), 0)} des paires) : une citation exacte "
                    "ne garantit pas qu'un argument soit pertinent.", icon=":material/info:")
        cols = st.columns(2)
        for col, stance, title, kind in ((cols[0], "pro", "Pour", "pro"),
                                         (cols[1], "contra", "Contre", "con")):  # fmt: skip
            for a in [x for x in s["arguments"] if x["criterion"] == c and x["stance"] == stance]:
                v_label, v_kind = VERDICT.get(a["critic_verdict"], ("—", "neutral"))
                html = (ui.badge(title, kind) + ui.badge(f"critique : {v_label}", v_kind)
                        + f"<p style='margin:.5rem 0'>{ui.escape(a['claim'])}</p>"
                        + "".join(ui.quote(q[:400]) for q in a["cited"][:3]))  # fmt: skip
                if not a["citation_valid"]:
                    html += ui.badge("citation non vérifiée", "neutral")
                col.markdown(f'<div class="ia-card">{html}</div>', unsafe_allow_html=True)

# --- 4. Facteurs de risque extraits ---
st.subheader("Les facteurs de risque relevés par l'agent extracteur")
f = s["factors"] or {}
sent = cites.get(row.project_id, {}).get("sentences", {})
found = {k: v for k, v in f.items() if v.get("status") == "found" and v.get("consistent")
         and v.get("ids_valid", True)}  # fmt: skip
if not f:
    st.info("Pas de facteurs extraits pour ce projet.")
else:
    st.caption(f"{len(found)} facteurs sur {len(f)} trouvés dans le dossier, chacun avec sa "
               "phrase source ; « non trouvé » est une réponse autorisée.")  # fmt: skip
    cols = st.columns(2)
    ordered = sorted(found.items(), key=lambda kv: FACTOR_LABELS.get(kv[0], kv[0]))
    for i, (k, v) in enumerate(ordered):
        value = v.get("value")
        value = VALUE_FR.get(str(value).lower(), value)
        quotes = [sent[str(j)] for j in v.get("sentence_ids", [])[:2] if str(j) in sent]
        html = (f"<h4>{ui.escape(FACTOR_LABELS.get(k, k))} : {ui.escape(str(value))}</h4>"
                + "".join(ui.quote(q) for q in quotes[:1]))  # fmt: skip
        cols[i % 2].markdown(f'<div class="ia-card" style="margin-bottom:.6rem">{html}</div>',
                             unsafe_allow_html=True)  # fmt: skip
    missing = sorted(FACTOR_LABELS.get(k, k) for k, v in f.items() if k not in found)
    if missing:
        st.caption("Non trouvés : " + ", ".join(missing) + ".")
ui.takeaway("Ces facteurs (réinstallation, cofinanceurs, capacité de l'agence…) portent un vrai "
            "signal, faible, et rendent le risque lisible ; ils n'ajoutent rien au texte complet "
            "pour prédire.")  # fmt: skip
