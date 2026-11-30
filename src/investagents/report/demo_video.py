"""Vidéo de démonstration commentée (MP4, voix française) de la démo en ligne.

Ce que fait ce fichier, dans l'ordre :

1. Lit le commentaire dans `demo_voix_template.md` : une section par page de l'appli, une phrase
   par ligne, avec la zone de l'écran à montrer. Les chiffres viennent de metrics.py (`{{clé}}`)
   ou de l'écran (`[[nom]]`) : aucun chiffre n'est tapé ici.
2. Préchauffage : un premier passage sur l'appli en ligne (sans enregistrer) la réveille et lit
   les chiffres affichés à l'écran (tampon de citations, issue réelle, effet du curseur α).
3. Voix : chaque phrase est lue par edge-tts (voix fr-FR-DeniseNeural, gratuite, sans clé) ; on
   mesure la durée de chaque phrase pour caler l'image dessus.
4. Enregistrement : Edge sans fenêtre, capture d'écran continue par le protocole DevTools
   (« screencast », 1600 × 900 : la capture se fait en pixels d'écran). Pour chaque phrase : la zone est amenée au centre par un
   défilement lent, surlignée en ambre, et le sous-titre s'affiche pendant que la phrase dure.
   Chaque étape a un délai maximal (`STEP_TIMEOUT`) : au-delà, le script s'arrête avec un message
   au lieu de rester bloqué (la version précédente était restée figée 1 h 54).
5. Montage avec ffmpeg (paquet imageio-ffmpeg) : images → H.264, phrases posées à l'instant exact
   où leur sous-titre est apparu, volume normalisé (loudnorm, −16 LUFS), sous-titres .srt intégrés.

Sorties : reports/demo_investagents_voix.mp4, .srt (sous-titres) et .md (texte parlé final,
avec l'heure de début de chaque page).
Lancer : `uv run python -m investagents.report.demo_video`
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import re
import shutil
import subprocess
import tempfile
import time
import wave
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from investagents.report.build import fill
from investagents.report.metrics import ROOT, load

DEMO = "https://investagents.streamlit.app"
TEMPLATE = Path(__file__).with_name("demo_voix_template.md")
OUT = ROOT / "reports" / "demo_investagents_voix.mp4"
SRT = OUT.with_suffix(".srt")
TEXT_OUT = OUT.with_suffix(".md")
WORK = Path(tempfile.gettempdir()) / "investagents_demo_voix"
PROFILE = WORK / "profil"

VOICE = "fr-FR-DeniseNeural"
VW, VH, DSF = 1600, 900, 1.2  # fenêtre 1600 × 900 ; la vidéo sort en 1600 × 900
SR = 48_000  # fréquence d'échantillonnage de la piste audio
GAP = 0.5  # silence après chaque phrase (s)
PAGE_PAUSE = 1.0  # silence avant de changer de page (s)
STEP_TIMEOUT = 90.0  # délai maximal d'une étape (s)
TARGET = (240.0, 300.0)  # durée visée : 4 à 5 minutes
BROWSER_ARGS = [  # pas de ralentissement des minuteurs d'une page sans fenêtre
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
    "--disable-backgrounding-occluded-windows",
]

NAV = {  # slug de la section → titre du lien dans la navigation de l'appli
    "accueil": "Accueil",
    "fiche": "Fiche projet",
    "resultats": "Résultats",
    "decision": "Décision multicritère",
    "agents": "Les agents",
    "limites": "Limites et honnêteté",
}
READY = {  # ce qui doit être affiché pour qu'une page soit prête
    "accueil": "css=.ia-hero .ia-bigs",
    "fiche": "css=.rp .sent",
    "resultats": "css=.ia-dots svg",
    "decision": "css=.dc",
    "agents": "h1=Les agents",
    "limites": "h1=Limites et honnêteté",
}
TARGETS = {  # cible du texte → zone de l'écran (voir FIND_JS)
    "hero": "css=.ia-hero h1",
    "label": "css=.ia-hero .ia-label",
    "qa": "css=.ia-qa",
    "big1": "css=.ia-bigs .ia-big:nth-child(1)",
    "big2": "css=.ia-bigs .ia-big:nth-child(2)",
    "big3": "css=.ia-bigs .ia-big:nth-child(3)",
    "bigs": "css=.ia-bigs",
    "select": 'css=[data-testid="stSelectbox"]',
    "replay": "css=.rp",
    "pro": 'css=.rp .arg[data-s="pro"]',
    "contra": 'css=.rp .arg[data-s="contra"]',
    "judge": "css=.rp .judge",
    "stamp": "css=.rp .stamp",
    "out": "css=.rp .out",
    "factors": "text=facteurs sur",
    "dots": "css=.ia-dots",
    "vault": "row=AUC-ROC sur le coffre-fort",
    "kpis": "row=Projets financés",
    "slider": 'css=[data-testid="stSlider"]',
    "grid": "css=.dc-grid",
    "fragile": "text=Fragile",
    "judges": "col=Les juges (bloc C)",
    "extractors": "col=Les extracteurs (bloc D)",
    "quotes": "metric=Citations exactes",
    "memory": "row=Projets reconnus",
    "limits": "row=Coffre-fort · AUC-ROC",
    "texts": "metric=Textes du coffre-fort",
    "backtest": "metric=Backtest",
}
# Prononciation : ce que la voix lit (le sous-titre garde l'écriture normale). Vérifié par une
# transcription automatique (Whisper) de la voix générée.
SPOKEN = {
    "AUC-PR": "A U C, P R",
    "AUC-ROC": "A U C, R O C",
    "IEG": "I E G",
}

FIND_JS = """
(spec) => {
  document.querySelectorAll('[data-ia-target]').forEach(e => e.removeAttribute('data-ia-target'));
  const i = spec.indexOf('='), kind = spec.slice(0, i), arg = spec.slice(i + 1);
  const low = s => (s || '').toLowerCase();  // innerText suit text-transform (majuscules)
  const has = (e, t) => low(e.innerText).includes(low(t));
  const smallest = list => list.sort((a, b) => a.innerText.length - b.innerText.length)[0];
  const metric = t => [...document.querySelectorAll('[data-testid="stMetric"]')].find(e => has(e, t));
  const head = t => [...document.querySelectorAll('h1, h2, h3')].find(e => has(e, t));
  let el = null;
  if (kind === 'css') el = document.querySelector(arg);
  else if (kind === 'metric') el = metric(arg);
  else if (kind === 'row') { const m = metric(arg); el = m && m.closest('[data-testid="stHorizontalBlock"]'); }
  else if (kind === 'col') { const h = head(arg); el = h && h.closest('[data-testid="stColumn"]'); }
  else if (kind === 'head') el = head(arg);
  else if (kind === 'h1') el = [...document.querySelectorAll('h1')].find(e => low(e.innerText).trim() === low(arg));
  else if (kind === 'text') el = smallest([...document.querySelectorAll(
    'p, [data-testid="stCaptionContainer"], .ia-take')].filter(e => has(e, arg)));
  if (!el || !el.getClientRects().length) return null;
  el.setAttribute('data-ia-target', '1');
  const r = el.getBoundingClientRect();
  return {top: r.top, height: r.height};
}
"""

SETUP_JS = """
() => {
  if (document.getElementById('ia-video-style')) return;
  const st = document.createElement('style');
  st.id = 'ia-video-style';
  st.textContent = `
    .ia-focus { outline: 3px solid #F2A33A !important; outline-offset: 6px;
                border-radius: 6px; box-shadow: 0 0 28px rgba(242,163,58,.30) !important;
                transition: outline-color .3s, box-shadow .3s; }
    #ia-subtitle { position: fixed; left: 50%; bottom: 26px; transform: translateX(-50%);
                   max-width: 1240px; padding: 10px 22px; border-radius: 6px;
                   background: rgba(24,26,32,.96); color: #f3eee4;
                   border: 1px solid rgba(242,163,58,.55); box-shadow: 0 6px 24px rgba(0,0,0,.5); text-align: center;
                   font: 500 25px/1.38 system-ui, "Segoe UI", sans-serif;
                   z-index: 2147483647; pointer-events: none; transition: opacity .2s; }`;
  document.head.appendChild(st);
  const el = document.createElement('div');
  el.id = 'ia-subtitle'; el.style.opacity = '0';
  document.body.appendChild(el);
}
"""
SUB_JS = """(t) => { const e = document.getElementById('ia-subtitle');
                     if (e) { e.textContent = t; e.style.opacity = t ? '1' : '0'; } }"""
FOCUS_JS = """(on) => { document.querySelectorAll('.ia-focus').forEach(e => e.classList.remove('ia-focus'));
                        const e = document.querySelector('[data-ia-target]');
                        if (on && e) e.classList.add('ia-focus'); }"""
SCROLLER_JS = """
() => { let e = document.querySelector('[data-ia-target]');
        for (; e; e = e.parentElement) {
          const s = getComputedStyle(e);
          if (/(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 4) {
            e.setAttribute('data-ia-scroller', '1'); return [e.scrollTop, e.scrollHeight - e.clientHeight]; } }
        return null; }
"""


# ------------------------------------------------------------------ le texte
@dataclass
class Cue:
    page: str  # titre de la section (Accueil, Fiche projet...)
    slug: str  # page de l'appli
    target: str  # cible (clé de TARGETS) ; « @slider » : bouger le curseur avant la phrase
    text: str  # sous-titre
    spoken: str = ""  # texte lu par la voix
    audio: np.ndarray | None = field(default=None, repr=False)
    start: float = 0.0  # instant d'affichage (horloge time.time())

    @property
    def duration(self) -> float:
        return 0.0 if self.audio is None else len(self.audio) / SR


def read_cues() -> list[Cue]:
    """Les phrases du commentaire, dans l'ordre, avec les chiffres de metrics.py."""
    text = fill(TEMPLATE.read_text(encoding="utf-8"), load())
    cues = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        head, _, body = block.partition("\n")
        page, _, slug = head.partition(" : ")
        for line in body.splitlines():
            m = re.match(r"> \[(@?\w+)\] (.+)", line)
            if m:
                cues.append(Cue(page.strip(), slug.strip(), m.group(1), m.group(2).strip()))
    return cues


SPACES = (chr(0xA0), chr(0x202F))


def spoken(text: str) -> str:
    """Le texte tel que la voix doit le lire : sigles épelés, « 0 / 50 » → « 0 sur 50 »,
    espaces des milliers retirées (« 8 260 » → « 8260 »), espaces insécables normalisées."""
    for sp in (" ", *SPACES):
        text = re.sub(rf"(?<=\d){sp}(?=\d{{3}}(?!\d))", "", text)
    for sp in SPACES:
        text = text.replace(sp, " ")
    text = re.sub(r"(?<=\d) / (?=\d)", " sur ", text)
    for word, say in SPOKEN.items():
        text = re.sub(rf"(?<![\w-]){re.escape(word)}(?![\w-])", say, text)
    return text


def fill_live(cues: list[Cue], live: dict[str, str]) -> None:
    """Remplace les [[nom]] par les valeurs lues à l'écran pendant le préchauffage."""
    for c in cues:
        for k, v in live.items():
            c.text = c.text.replace(f"[[{k}]]", v)
        missing = re.findall(r"\[\[(\w+)\]\]", c.text)
        if missing:
            raise RuntimeError(f"valeur non lue à l'écran : {missing} dans « {c.text} »")
        c.spoken = spoken(c.text)


# ------------------------------------------------------------------ la voix
def ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def decode(path: Path) -> np.ndarray:
    raw = subprocess.run([ffmpeg(), "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1",
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout  # fmt: skip
    return np.frombuffer(raw, np.int16)


async def synthesize(cues: list[Cue], rate: str) -> None:
    """Une phrase = un fichier mp3 (edge-tts), mis en cache selon (voix, débit, texte)."""
    import edge_tts

    cache = WORK / "voix"
    cache.mkdir(parents=True, exist_ok=True)
    for c in cues:
        key = hashlib.sha1(f"{VOICE}|{rate}|{c.spoken}".encode()).hexdigest()[:16]
        path = cache / f"{key}.mp3"
        if not path.exists():
            await asyncio.wait_for(edge_tts.Communicate(c.spoken, VOICE, rate=rate).save(str(path)),
                                   STEP_TIMEOUT)  # fmt: skip
        c.audio = decode(path)


def estimate(cues: list[Cue]) -> float:
    """Durée prévue : voix + silences + changements de page (≈ 3 s chacun, mesuré en ligne)."""
    pages = sum(1 for a, b in zip(cues, cues[1:], strict=False) if a.page != b.page)
    return sum(c.duration + GAP for c in cues) + pages * (PAGE_PAUSE + 3.0) + 12.0


# ------------------------------------------------------------------ pilotage de l'appli
class Stop(RuntimeError):
    """Une étape a échoué ou dépassé son délai : on arrête proprement."""


async def step(name: str, coro, timeout: float = STEP_TIMEOUT):
    try:
        return await asyncio.wait_for(coro, timeout)
    except TimeoutError as e:
        raise Stop(f"étape « {name} » : plus de {timeout:.0f} s, arrêt") from e


async def app_frame(page):
    """Le cadre de l'appli : Streamlit Cloud la sert dans la page ou dans un cadre intérieur."""
    while True:
        for fr in page.frames:
            try:
                if await fr.locator('[data-testid="stSidebarNav"]').count():
                    return fr
            except Exception:  # cadre détaché pendant un rechargement
                continue
        await asyncio.sleep(0.5)


async def find(fr, spec: str):
    return await fr.evaluate(FIND_JS, spec)


async def wait_for(fr, spec: str):
    while not await find(fr, spec):
        await asyncio.sleep(0.3)


async def goto(fr, slug: str) -> None:
    """Changer de page par le lien de navigation (il reste dans la page, même masqué en mode
    présentation), puis attendre que la page soit affichée."""
    title = NAV[slug]
    ok = await fr.evaluate(
        """(t) => { const a = [...document.querySelectorAll('[data-testid="stSidebarNav"] a')]
                      .find(a => a.textContent.includes(t));  // masqué : innerText vide
                    if (a) a.click(); return !!a; }""",
        title,
    )
    if not ok:
        raise Stop(f"lien de navigation « {title} » introuvable")
    await step(f"chargement de {title}", wait_for(fr, READY[slug]))
    await asyncio.sleep(0.8)


async def scroll_to_target(fr, seconds: float) -> None:
    """Défilement lent (piloté d'ici, sans minuteur JavaScript) pour centrer la cible."""
    box = await fr.evaluate(
        """() => { const e = document.querySelector('[data-ia-target]'); if (!e) return null;
                   const r = e.getBoundingClientRect(); return [r.top, r.height, innerHeight]; }"""
    )
    sc = await fr.evaluate(SCROLLER_JS)
    if not box or not sc:
        return
    top, height, vh = box
    y0, ymax = sc
    # au centre si la zone tient dans l'écran, sinon son haut à 12 % de l'écran
    goal = top - (vh - height) / 2 if height < 0.7 * vh else top - 0.12 * vh
    y1 = max(0.0, min(ymax, y0 + goal))
    n = max(1, int(seconds * 30))
    for i in range(1, n + 1):
        u = i / n
        y = y0 + (y1 - y0) * (3 * u * u - 2 * u * u * u)  # départ et arrivée en douceur
        await fr.evaluate("(y) => document.querySelector('[data-ia-scroller]').scrollTo(0, y)", y)
        await asyncio.sleep(1 / 30)


async def metric_value(fr, label: str) -> str:
    for _ in range(40):  # l'indicateur peut s'afficher un peu après le reste de la page
        v = await metric_once(fr, label)
        if v:
            return v
        await asyncio.sleep(0.5)
    seen = await fr.evaluate("""() => [...document.querySelectorAll('[data-testid="stMetric"]')]
                                .map(e => e.innerText.slice(0, 60))""")
    raise Stop(f"indicateur « {label} » introuvable ; affichés : {seen}")


async def metric_once(fr, label: str) -> str | None:
    v = await fr.evaluate(
        """(t) => { const m = [...document.querySelectorAll('[data-testid="stMetric"]')]
                      .find(e => e.innerText.toLowerCase().includes(t.toLowerCase()));
                    const v = m && m.querySelector('[data-testid="stMetricValue"]');
                    return v ? v.innerText.trim() : null; }""",
        label,
    )
    return " ".join(v.split()) if v else None


async def text_of(fr, selector: str) -> str:
    return " ".join((await fr.locator(selector).first.inner_text()).split())


# ------------------------------------------------------------------ actions propres à une phrase
async def choose_project(fr) -> None:
    await fr.locator('[data-testid="stSelectbox"]').first.click()
    await asyncio.sleep(0.6)
    await fr.locator('[role="option"]').nth(3).click()
    await asyncio.sleep(1.5)
    await step("fiche du projet choisi", wait_for(fr, "css=.rp .sent"))


async def read_fiche(fr) -> dict[str, str]:
    """Chiffres de la fiche lus à l'écran : tampon, issue réelle, note du Juge, ML, facteurs."""
    stamp = await text_of(fr, ".rp .stamp")
    out = await text_of(fr, ".rp .out")
    cap = await fr.evaluate(
        """() => { const c = [...document.querySelectorAll('[data-testid="stCaptionContainer"]')]
                     .find(e => /facteurs sur/.test(e.innerText)); return c ? c.innerText : ''; }"""
    )
    m_stamp = re.search(r"(\d+) / (\d+) citations", stamp, re.I)
    m_issue = re.search(r"Issue réelle\s*:\s*([^,]+?)\s*,", out)
    m_juge = re.search(r"en moyenne ([\d,]+)/10", out)
    m_ml = re.search(r"machine learning (\d+\s*%)", out)
    m_fac = re.search(r"(\d+) facteurs sur (\d+) trouvés", cap)
    if not all((m_stamp, m_issue, m_juge, m_ml, m_fac)):
        raise Stop(f"fiche : chiffres illisibles à l'écran ({stamp!r}, {out[:120]!r}, {cap!r})")
    return {
        "stamp": f"{m_stamp[1]} citations sur {m_stamp[2]}",
        "issue": m_issue[1],
        "juge": m_juge[1],
        "ml": " ".join(m_ml[1].split()),
        "facteurs": f"{m_fac[1]} facteurs sur {m_fac[2]} trouvés dans le dossier",
    }


ALPHA_FROM, ALPHA_TO = 0.50, 0.20  # le curseur α passe de sa valeur par défaut à 0,20


async def drag_alpha(fr, page, value: float) -> None:
    """Glisser le curseur α à la souris jusqu'à `value`, en un seul geste.

    Au clavier, chaque cran relance l'appli et « vient d'entrer / de sortir » ne montre alors que
    le dernier cran ; un glisser n'envoie la valeur qu'au relâchement (un seul recalcul)."""
    inp = fr.locator('[data-testid="stSlider"] input[type="range"]').first
    await inp.evaluate("e => e.closest('[data-testid=\"stSlider\"]').scrollIntoView({block: 'center'})")
    await asyncio.sleep(0.4)
    thumb = await inp.evaluate(
        """e => { const t = e.parentElement.parentElement, tr = t.parentElement;
                  const a = t.getBoundingClientRect(), b = tr.getBoundingClientRect();
                  return [a.left + a.width / 2, a.top + a.height / 2, b.left, b.width]; }""")
    off = await fr.evaluate(
        """() => { if (window === window.top) return [0, 0];
                   const r = window.frameElement.getBoundingClientRect(); return [r.left, r.top]; }""")
    x0, y0, left, width = thumb
    x1 = left + value * width
    await page.mouse.move(x0 + off[0], y0 + off[1])
    await page.mouse.down()
    for i in range(1, 31):  # glissement visible, environ 1 s
        await page.mouse.move(x0 + (x1 - x0) * i / 30 + off[0], y0 + off[1])
        await asyncio.sleep(0.035)
    await page.mouse.up()
    got = await inp.get_attribute("aria-valuetext")
    if got != f"{value:.2f}":
        raise Stop(f"curseur α à {got} au lieu de {value:.2f}")


async def read_kpis(fr) -> tuple[str, str]:
    return (await metric_value(fr, "impact moyenne"), await metric_value(fr, "Réussite attendue"))


async def move_slider(fr, page) -> dict[str, str]:
    """α de 0,50 à 0,20 ; renvoie ce qui change à l'écran."""
    impact0, p0 = await read_kpis(fr)
    await drag_alpha(fr, page, ALPHA_TO)
    await step("portefeuille recomposé", wait_for(fr, "css=.dc.in"))
    await asyncio.sleep(1.5)
    impact1, p1 = await read_kpis(fr)
    n_in = await fr.locator(".dc.in").count()
    n_out = await fr.locator(".dc.out").count()
    return {"entrent": str(n_in), "sortent": str(n_out), "impact_avant": impact0.split(" /")[0],
            "impact_apres": impact1.split(" /")[0], "reussite_avant": p0, "reussite_apres": p1}  # fmt: skip


def expected_change() -> dict[str, str]:
    """Le même changement calculé en Python avec le code de l'appli (contrôle de l'écran)."""
    import logging

    logging.getLogger("streamlit").setLevel(logging.ERROR)
    from investagents.app import data

    w = (1, 1, 1, 1, 1)  # poids par défaut de la page
    a = set(data.select_portfolio(ALPHA_FROM, w, 0.25).key)
    b = set(data.select_portfolio(ALPHA_TO, w, 0.25).key)
    return {"entrent": str(len(b - a)), "sortent": str(len(a - b))}


async def open_app(page) -> object:
    await step("ouverture de l'appli", page.goto(DEMO, wait_until="domcontentloaded"), 180)
    fr = await step("appli prête", app_frame(page), 240)
    await step("accueil affiché", wait_for(fr, READY["accueil"]), 240)
    await fr.get_by_role("button", name="Mode présentation").click()
    await step("mode présentation", wait_for(fr, "css=.ia-hero .ia-bigs"))
    await asyncio.sleep(1.5)
    return fr


async def warm_up(ctx) -> dict[str, str]:
    """Premier passage, sans enregistrer : réveille l'appli et lit les chiffres de l'écran."""
    page = await ctx.new_page()
    fr = await open_app(page)
    for slug in ("fiche", "resultats", "decision", "agents", "limites"):
        await goto(fr, slug)
        if slug == "fiche":
            await choose_project(fr)
            await fr.locator(".rp .skip").click()
            await fr.locator(".rp .reveal").click()
            await asyncio.sleep(0.5)
            live = await read_fiche(fr)
        if slug == "decision":
            live |= await move_slider(fr, page)
    await page.close()
    return live


# ------------------------------------------------------------------ enregistrement
async def record(ctx, cues: list[Cue], live: dict[str, str], frames_dir: Path):
    page = await ctx.new_page()
    fr = await open_app(page)
    await fr.evaluate(SETUP_JS)
    frames: list[tuple[float, Path]] = []
    cdp = await ctx.new_cdp_session(page)

    async def on_frame(params) -> None:
        path = frames_dir / f"{len(frames):06d}.jpg"
        path.write_bytes(base64.b64decode(params["data"]))
        frames.append((params["metadata"]["timestamp"], path))
        try:
            await cdp.send("Page.screencastFrameAck", {"sessionId": params["sessionId"]})
        except Exception:  # capture déjà arrêtée
            pass

    cdp.on("Page.screencastFrame", lambda p: asyncio.ensure_future(on_frame(p)))
    await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92,
                                            "maxWidth": round(VW * DSF),
                                            "maxHeight": round(VH * DSF)})  # fmt: skip
    await asyncio.sleep(1.0)
    current = "accueil"
    starts: dict[str, float] = {}
    for c in cues:
        if c.slug != current:
            await fr.evaluate(SUB_JS, "")
            await fr.evaluate(FOCUS_JS, False)
            await asyncio.sleep(PAGE_PAUSE)
            await goto(fr, c.slug)
            await fr.evaluate(SETUP_JS)  # le style survit, mais on s'en assure
            current = c.slug
            if c.slug == "fiche":
                await choose_project(fr)
        target = c.target
        # actions à faire avant certaines phrases
        if c.slug == "fiche" and target == "replay":
            await fr.locator(".rp .go").click()
        if c.slug == "fiche" and target == "judge":
            await step("fin du débat", wait_for(fr, "css=.rp .stamp"))
        if c.slug == "fiche" and target == "stamp":
            got = await read_fiche_stamp(fr)
            if got != live["stamp"]:
                raise Stop(f"tampon différent du préchauffage : {got} / {live['stamp']}")
        if c.slug == "fiche" and target == "out" and await fr.locator(".rp .reveal").is_visible():
            await fr.locator(".rp .reveal").click()
            await asyncio.sleep(0.4)
        if target == "@slider":
            changed = await move_slider(fr, page)
            if any(changed[k] != live[k] for k in changed):
                raise Stop(f"curseur : écran différent du préchauffage : {changed}")
            target = "slider"
        if c.slug == "fiche" and target in ("pro", "contra"):
            await step(f"argument {target}", wait_for(fr, TARGETS[target]))
        # la phrase : sous-titre, zone amenée au centre et surlignée, voix (posée au montage)
        if not await find(fr, TARGETS[target]):
            raise Stop(f"zone « {target} » introuvable sur la page {c.page}")
        starts.setdefault(c.page, time.time())
        c.start = time.time()
        await fr.evaluate(SUB_JS, c.text)
        await fr.evaluate(FOCUS_JS, True)
        await step(f"défilement ({c.page}, {target})",
                   scroll_to_target(fr, min(1.6, max(0.6, c.duration / 3))))  # fmt: skip
        rest = c.start + c.duration + GAP - time.time()
        if rest > 0:
            await asyncio.sleep(rest)
    await fr.evaluate(SUB_JS, "")
    await fr.evaluate(FOCUS_JS, False)
    await asyncio.sleep(1.5)
    end = time.time()
    await cdp.send("Page.stopScreencast")
    await asyncio.sleep(0.5)
    await page.close()
    return frames, starts, end


async def read_fiche_stamp(fr) -> str:
    m = re.search(r"(\d+) / (\d+) citations", await text_of(fr, ".rp .stamp"), re.I)
    if not m:
        raise Stop("tampon de citations illisible")
    return f"{m[1]} citations sur {m[2]}"


# ------------------------------------------------------------------ montage
def srt_time(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    return f"{ms // 3_600_000:02d}:{ms // 60_000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def mmss(t: float) -> str:
    return f"{int(t) // 60}:{int(t) % 60:02d}"


def assemble(cues, frames, starts, end, work: Path) -> float:
    t0 = frames[0][0]
    total = end - t0
    # 1. images : chaque capture dure jusqu'à la suivante
    lines = ["ffconcat version 1.0"]
    for (ts, path), nxt in zip(frames, [f[0] for f in frames[1:]] + [end], strict=True):
        lines += [f"file '{path.as_posix()}'", f"duration {max(0.001, nxt - ts):.4f}"]
    lines.append(f"file '{frames[-1][1].as_posix()}'")
    (work / "images.txt").write_text("\n".join(lines), encoding="utf-8")
    # 2. voix : chaque phrase posée à l'instant où son sous-titre est apparu
    track = np.zeros(int(total * SR) + SR, np.int16)
    for c in cues:
        i = int((c.start - t0) * SR)
        track[i : i + len(c.audio)] = c.audio[: len(track) - i]
    with wave.open(str(work / "voix.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(track.tobytes())
    # 3. sous-titres
    rows = []
    for k, c in enumerate(cues, 1):
        a, b = c.start - t0, c.start - t0 + c.duration
        rows.append(f"{k}\n{srt_time(a)} --> {srt_time(b)}\n{c.text}\n")
    SRT.write_text("\n".join(rows), encoding="utf-8")
    # 4. MP4 : H.264 1080p, AAC, volume normalisé, sous-titres intégrés (piste désactivable)
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "concat", "-safe", "0", "-i", str(work / "images.txt"),
                    "-i", str(work / "voix.wav"), "-i", str(SRT),
                    "-map", "0:v", "-map", "1:a", "-map", "2:s",
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "slow",
                    "-crf", "20", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(SR),
                    "-c:a", "aac", "-b:a", "160k", "-c:s", "mov_text",
                    "-metadata:s:s:0", "language=fre", "-metadata:s:a:0", "language=fre",
                    "-t", f"{total:.3f}", "-movflags", "+faststart", str(OUT)],
                   check=True)  # fmt: skip
    # 5. le texte parlé final, avec l'heure de début de chaque page
    out = ["# Vidéo de démo commentée : texte parlé final", "",
           f"*Généré par `report/demo_video.py` le {time.strftime('%Y-%m-%d')} · voix {VOICE} "
           f"(edge-tts) · durée {mmss(total)} ({total:.1f} s).*", ""]  # fmt: skip
    page = None
    for c in cues:
        if c.page != page:
            page = c.page
            out += ["", f"## {mmss(starts[page] - t0)} · {page}", ""]
        out.append(f"- `{mmss(c.start - t0)}` {c.text}")
    TEXT_OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    return total


async def main_async() -> None:
    from playwright.async_api import async_playwright

    cues = read_cues()
    shutil.rmtree(PROFILE, ignore_errors=True)
    frames_dir = WORK / "images"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True)
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            str(PROFILE), channel="msedge", headless=True, args=BROWSER_ARGS,
            viewport={"width": VW, "height": VH}, device_scale_factor=DSF)  # fmt: skip
        ctx.set_default_timeout(STEP_TIMEOUT * 1000)
        live = await step("préchauffage", warm_up(ctx), 600)
        print("lu à l'écran :", live)
        exp = expected_change()
        if any(live[k] != v for k, v in exp.items()):
            raise Stop(f"curseur : l'écran ({live}) ne correspond pas au calcul Python ({exp})")
        fill_live(cues, live)
        rate = "+0%"
        await synthesize(cues, rate)
        est = estimate(cues)
        if est < TARGET[0] + 10:  # sous 4 min : voix un peu plus lente, sans ajouter de texte
            rate = "-7%"
            await synthesize(cues, rate)
            est = estimate(cues)
        print(f"voix : {VOICE}, débit {rate}, {len(cues)} phrases, durée prévue {mmss(est)}")
        if not TARGET[0] <= est <= TARGET[1]:
            raise Stop(f"durée prévue {mmss(est)} hors de 4 à 5 min : texte à ajuster")
        frames, starts, end = await step("enregistrement", record(ctx, cues, live, frames_dir), 900)
        await ctx.close()
    total = assemble(cues, frames, starts, end, WORK)
    size = OUT.stat().st_size / 1e6
    print(f"écrit : {OUT.relative_to(ROOT)} ({size:.1f} Mo, {mmss(total)}), "
          f"{SRT.relative_to(ROOT)}, {TEXT_OUT.relative_to(ROOT)}")  # fmt: skip
    t0 = frames[0][0]
    for page, t in starts.items():
        print(f"  {mmss(t - t0)}  {page}")


def main() -> None:
    try:
        asyncio.run(main_async())
    except Stop as e:
        raise SystemExit(f"ARRÊT : {e}") from None


if __name__ == "__main__":
    main()
