import math
import os
from datetime import datetime

import joblib
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Smart Power Monitor", page_icon="⚡", layout="wide")

COLORS = {"NORMAL": "#2dd4a8", "CHECK": "#ffb020", "ALERT": "#ff5d5d"}
EXPECTED_COLOR = "#38bdf8"
HISTORY_COLOR = "#5b7da0"

# ------------------------------------------------------------------ styling
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600&family=Sora:wght@500;600;700&display=swap');

@property --ang { syntax: '<angle>'; initial-value: 0deg; inherits: false; }
@property --i   { syntax: '<integer>'; initial-value: 0; inherits: false; }
@property --d   { syntax: '<integer>'; initial-value: 0; inherits: false; }

:root {
  --bg: #060d16; --panel: #0c1826; --panel-2: #102236; --line: #1b3148;
  --text: #e6eef7; --muted: #8ea3b8; --amber: #ffb020; --cyan: #38bdf8;
}

html, body, .stApp, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp {
  isolation: isolate; color: var(--text);
  background:
    linear-gradient(rgba(56,189,248,.035) 1px, transparent 1px) 0 0 / 46px 46px,
    linear-gradient(90deg, rgba(56,189,248,.035) 1px, transparent 1px) 0 0 / 46px 46px,
    var(--bg);
}
.stApp::before, .stApp::after { content: ""; position: fixed; border-radius: 50%; z-index: -1; pointer-events: none; filter: blur(30px); }
.stApp::before { width: 560px; height: 560px; left: -140px; top: -120px;
  background: radial-gradient(circle, rgba(255,176,32,.20), transparent 65%); animation: drift1 16s ease-in-out infinite alternate; }
.stApp::after { width: 620px; height: 620px; right: -160px; bottom: -160px;
  background: radial-gradient(circle, rgba(56,189,248,.18), transparent 65%); animation: drift2 20s ease-in-out infinite alternate; }
@keyframes drift1 { to { transform: translate(180px, 120px) scale(1.15); } }
@keyframes drift2 { to { transform: translate(-200px, -90px) scale(1.1); } }

#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2rem; max-width: 1180px; }
h1, h2, h3, h4 { font-family: 'Sora', sans-serif !important; color: var(--text) !important; letter-spacing: -.01em; }

/* ---------- hero ---------- */
.hero { position: relative; overflow: hidden; display: flex; align-items: center; gap: 18px; flex-wrap: wrap;
  padding: 24px 26px 30px; border-radius: 20px; margin-bottom: 22px; border: 1.5px solid transparent;
  background: linear-gradient(120deg, #0f2236, #0a1622) padding-box,
              conic-gradient(from var(--ang), transparent 0 68%, rgba(255,176,32,.95) 84%, transparent 100%) border-box;
  animation: spin 6s linear infinite, panelIn .8s cubic-bezier(.2,.9,.25,1) backwards; }
@keyframes spin { to { --ang: 360deg; } }
.hero-mark { width: 56px; height: 56px; border-radius: 15px; display: grid; place-items: center; font-size: 28px;
  color: #1a1200; background: linear-gradient(145deg, #ffd166, #ffb020); animation: glowMark 2.4s ease-in-out infinite alternate; }
@keyframes glowMark { from { box-shadow: 0 0 14px rgba(255,176,32,.25); } to { box-shadow: 0 0 38px rgba(255,176,32,.6); } }
.hero-body { flex: 1 1 360px; }
.hero h1 { margin: 0; padding: 0; font-size: 2rem; font-weight: 700; }
.hero p { margin: 5px 0 0; color: var(--muted); font-size: .98rem; max-width: 640px; line-height: 1.5; }
.hero-pill { margin-left: auto; padding: 8px 14px; border-radius: 999px; font-size: .85rem; display: inline-flex; align-items: center; gap: 9px;
  background: rgba(45,212,168,.10); border: 1px solid rgba(45,212,168,.35); color: #7ff0cf; }
.dot { width: 8px; height: 8px; border-radius: 50%; background: #2dd4a8; animation: ping 1.8s ease-out infinite; }
@keyframes ping { 0% { box-shadow: 0 0 0 0 rgba(45,212,168,.8); } 100% { box-shadow: 0 0 0 12px rgba(45,212,168,0); } }
.trace { position: absolute; left: 0; right: 0; bottom: 4px; width: 100%; height: 22px; opacity: .55; }
.trace path { stroke-dasharray: 110 520; animation: flow 3.6s linear infinite; }
@keyframes flow { from { stroke-dashoffset: 630; } to { stroke-dashoffset: 0; } }

@keyframes panelIn { from { opacity: 0; transform: translateY(18px); } }

/* ---------- sections and panels ---------- */
.sec { display: flex; align-items: center; gap: 10px; margin: 2px 0 12px; }
.sec b { font-family: 'Sora', sans-serif; font-size: 1.05rem; font-weight: 600; }
.sec span { color: var(--muted); font-size: .85rem; }
.sec i { width: 4px; height: 18px; border-radius: 3px; background: var(--amber); display: block; }
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: rgba(12,24,38,.88); border: 1px solid var(--line) !important; border-radius: 18px; padding: 8px 10px;
  backdrop-filter: blur(6px); animation: panelIn .7s cubic-bezier(.2,.9,.25,1) backwards; transition: border-color .25s ease; }
div[data-testid="stVerticalBlockBorderWrapper"]:hover { border-color: #2a4764 !important; }

/* ---------- inputs ---------- */
label p, .stSlider label p, .stNumberInput label p, .stSelectbox label p { color: var(--muted) !important; font-size: .88rem !important; }
div[data-baseweb="input"], div[data-baseweb="base-input"], div[data-baseweb="select"] > div {
  background: var(--panel-2) !important; border-color: var(--line) !important; border-radius: 10px !important; transition: box-shadow .2s ease, border-color .2s ease; }
div[data-baseweb="input"] input, div[data-baseweb="select"] div { color: var(--text) !important; }
div[data-baseweb="input"]:focus-within { border-color: var(--amber) !important; box-shadow: 0 0 0 3px rgba(255,176,32,.18); }
.stNumberInput button { background: transparent !important; color: var(--muted) !important; }
div[data-testid="stSlider"] [role="slider"] { background: var(--amber) !important; box-shadow: 0 0 0 5px rgba(255,176,32,.18); transition: box-shadow .2s ease; }
div[data-testid="stSlider"] [role="slider"]:hover { box-shadow: 0 0 0 9px rgba(255,176,32,.22); }
div[data-testid="stSliderThumbValue"], div[data-testid="stTickBarMin"], div[data-testid="stTickBarMax"] { color: var(--amber) !important; }

/* ---------- buttons ---------- */
button[kind="primary"], button[data-testid="stBaseButton-primary"] {
  position: relative; overflow: hidden; background: linear-gradient(145deg, #ffd166, #ffb020) !important; color: #1a1200 !important;
  border: none !important; border-radius: 12px !important; font-weight: 700 !important; padding: .75rem 2.4rem !important; font-size: 1.02rem !important;
  animation: btnGlow 2.2s ease-in-out infinite alternate; transition: transform .15s ease; }
@keyframes btnGlow { from { box-shadow: 0 6px 18px rgba(255,176,32,.22); } to { box-shadow: 0 10px 36px rgba(255,176,32,.5); } }
button[kind="primary"]::after, button[data-testid="stBaseButton-primary"]::after {
  content: ""; position: absolute; inset: 0; transform: translateX(-130%);
  background: linear-gradient(110deg, transparent 30%, rgba(255,255,255,.6) 50%, transparent 70%); }
button[kind="primary"]:hover::after, button[data-testid="stBaseButton-primary"]:hover::after { transform: translateX(130%); transition: transform .8s ease; }
button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover { transform: translateY(-2px); }
button[kind="primary"]:active, button[data-testid="stBaseButton-primary"]:active { transform: scale(.97); }
button[kind="secondary"], button[data-testid="stBaseButton-secondary"] {
  background: var(--panel-2) !important; color: var(--text) !important; border: 1px solid var(--line) !important;
  border-radius: 12px !important; font-weight: 600 !important; transition: all .18s ease; }
button[kind="secondary"]:hover, button[data-testid="stBaseButton-secondary"]:hover { border-color: var(--amber) !important; color: var(--amber) !important; transform: translateY(-1px); }
button:focus-visible { outline: 2px solid var(--cyan) !important; outline-offset: 2px; }

div[role="radiogroup"] label { background: var(--panel-2); border: 1px solid var(--line); padding: 8px 16px; border-radius: 10px; margin-right: 6px; transition: all .18s ease; }
div[role="radiogroup"] label:hover { border-color: #3a5a7a; transform: translateY(-1px); }
div[role="radiogroup"] label:has(input:checked) { border-color: var(--amber); background: rgba(255,176,32,.12); box-shadow: 0 0 16px rgba(255,176,32,.2); }
div[role="radiogroup"] label p { color: var(--text) !important; font-weight: 600; }

/* ---------- status ---------- */
.badge { --c: #2dd4a8; display: inline-block; padding: 8px 22px; border-radius: 999px; font-family: 'Sora', sans-serif;
  font-weight: 700; letter-spacing: .12em; font-size: 1.05rem; color: var(--c); background: color-mix(in srgb, var(--c) 13%, transparent);
  border: 1px solid color-mix(in srgb, var(--c) 55%, transparent); animation: pop .6s cubic-bezier(.2,1.6,.4,1) backwards, ring 1.8s ease-out 0.6s infinite; }
.badge.CHECK { --c: #ffb020; } .badge.ALERT { --c: #ff5d5d; animation: pop .6s cubic-bezier(.2,1.6,.4,1) backwards, ring 1s ease-out .6s infinite; }
@keyframes pop { from { transform: scale(.4); opacity: 0; } }
@keyframes ring { 0% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--c) 60%, transparent); } 100% { box-shadow: 0 0 0 16px transparent; } }
.action { margin-top: 12px; font-size: 1rem; line-height: 1.55; animation: fadeUp .6s ease .3s backwards; }
@keyframes fadeUp { from { opacity: 0; transform: translateY(10px); } }

/* ---------- gauge ---------- */
.gauge-wrap { text-align: center; margin-top: 6px; }
.zone { stroke-dasharray: 1; stroke-dashoffset: 0; animation: draw .8s ease-out backwards; }
@keyframes draw { from { stroke-dashoffset: 1; } }
.needle { transform-origin: 150px 150px; animation: sweep 1.6s cubic-bezier(.25,.8,.3,1) .5s backwards; }
@keyframes sweep { from { transform: rotate(-90deg); } 65% { transform: rotate(calc(var(--a) * 1.12)); } }
.tremble { transform-origin: 150px 150px; animation: tremble 2.8s ease-in-out 2.1s infinite alternate; }
@keyframes tremble { from { transform: rotate(-1.3deg); } to { transform: rotate(1.3deg); } }
.halo { transform-origin: 150px 150px; animation: breathe 3s ease-in-out infinite alternate; }
@keyframes breathe { from { transform: scale(.85); opacity: .5; } to { transform: scale(1.1); opacity: 1; } }
.gval { animation: fadeUp .6s ease 1s backwards; }

/* ---------- tiles ---------- */
.tiles { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.tile { background: var(--panel-2); border: 1px solid var(--line); border-radius: 14px; padding: 14px; transition: transform .2s ease, border-color .2s ease; animation: fadeUp .6s ease backwards; }
.tile:nth-child(2) { animation-delay: .1s; } .tile:nth-child(3) { animation-delay: .2s; }
.tile:hover { transform: translateY(-3px); border-color: #35577a; }
.tile small { color: var(--muted); font-size: .8rem; display: block; margin-bottom: 4px; }
.tile .v { font-family: 'Sora', sans-serif; font-size: 1.75rem; font-weight: 700; font-variant-numeric: tabular-nums; }
.tile .u { color: var(--muted); font-size: .8rem; margin-left: 4px; }
.tile .s { color: var(--muted); font-size: .76rem; margin-top: 3px; }
.cnt { --i: var(--ti); --d: var(--td); counter-reset: ci var(--i) cd var(--d); animation: cnt 1.3s cubic-bezier(.2,.8,.2,1) backwards; }
.cnt::after { content: counter(ci) "." counter(cd); }
@keyframes cnt { from { --i: 0; --d: 0; } }

/* ---------- band bars ---------- */
.bars { margin-top: 18px; }
.brow { margin-bottom: 14px; }
.brow .lab { display: flex; justify-content: space-between; font-size: .85rem; color: var(--muted); margin-bottom: 6px; }
.brow .lab b { color: var(--text); font-variant-numeric: tabular-nums; }
.track { position: relative; height: 14px; border-radius: 8px; background: #0a1522; border: 1px solid var(--line); overflow: hidden; }
.fill { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 8px; transform-origin: left; animation: grow 1.1s cubic-bezier(.2,.9,.25,1) .2s backwards; }
@keyframes grow { from { transform: scaleX(0); } }
.band { position: absolute; top: 0; bottom: 0; background: rgba(45,212,168,.18); border-left: 1px dashed rgba(45,212,168,.8); border-right: 1px dashed rgba(45,212,168,.8); animation: fadeUp .8s ease .9s backwards; }
.legend { color: var(--muted); font-size: .78rem; margin-top: 4px; }
.legend em { font-style: normal; color: #7ff0cf; }

/* ---------- context chart ---------- */
.chart { display: flex; gap: 16px; align-items: stretch; height: 230px; padding-top: 4px; }
.ccol { flex: 1; display: flex; flex-direction: column; align-items: center; min-width: 0; }
.cbarwrap { flex: 1; width: 100%; display: flex; align-items: flex-end; padding-top: 28px; box-sizing: border-box; border-bottom: 1px solid var(--line); }
.cb { position: relative; width: 100%; }
.cbar { height: 100%; border-radius: 10px 10px 3px 3px; transform-origin: bottom; animation: rise .9s cubic-bezier(.2,.9,.25,1) backwards; transition: filter .2s ease; }
.ccol:hover .cbar { filter: brightness(1.25); }
@keyframes rise { from { transform: scaleY(0); } }
.cval { position: absolute; top: -24px; left: 0; right: 0; text-align: center; font-family: 'Sora', sans-serif; font-weight: 600; font-size: .9rem; animation: fadeUp .6s ease 1s backwards; }
.clab { margin-top: 8px; font-size: .78rem; color: var(--muted); text-align: center; line-height: 1.25; }

@media (max-width: 760px) { .tiles { grid-template-columns: 1fr; } .hero-pill { margin-left: 0; } .chart { gap: 8px; } }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }
</style>
"""


def html(markup: str) -> None:
    """Render HTML without markdown treating indented or blank lines as code."""
    flat = "\n".join(line.strip() for line in markup.strip().splitlines() if line.strip())
    st.markdown(flat, unsafe_allow_html=True)


def section(title: str, hint: str = "") -> None:
    html(f'<div class="sec"><i></i><b>{title}</b><span>{hint}</span></div>')


# ------------------------------------------------------------------ visuals
def _pt(frac: float, radius: float, cx: float = 150, cy: float = 150):
    theta = math.pi * (1 - frac)
    return cx + radius * math.cos(theta), cy - radius * math.sin(theta)


def _arc(f1: float, f2: float, radius: float, color: str, delay: float, width: int = 18) -> str:
    x1, y1 = _pt(f1, radius)
    x2, y2 = _pt(f2, radius)
    return (f'<path class="zone" pathLength="1" style="animation-delay:{delay:.2f}s" '
            f'd="M {x1:.2f} {y1:.2f} A {radius} {radius} 0 0 1 {x2:.2f} {y2:.2f}" '
            f'stroke="{color}" stroke-width="{width}" fill="none"/>')


def gauge_svg(deviation: float, threshold: float, status: str) -> str:
    """Dial: centre = zero deviation, the ends = +/- 2x the alert threshold."""
    span = 2 * threshold
    frac = max(0.0, min(1.0, (deviation + span) / (2 * span)))
    angle = (frac - 0.5) * 180
    color = COLORS[status]
    zones = [(0.0, .25, "#ff5d5d"), (.25, .375, "#ffb020"), (.375, .625, "#2dd4a8"),
             (.625, .75, "#ffb020"), (.75, 1.0, "#ff5d5d")]
    arcs = "".join(_arc(a, b, 112, c, i * 0.12) for i, (a, b, c) in enumerate(zones))
    ticks = ""
    for f in (0.0, .25, .5, .75, 1.0):
        x1, y1 = _pt(f, 88)
        x2, y2 = _pt(f, 99)
        ticks += f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#3a536c" stroke-width="2"/>'
    lx, _ = _pt(0.0, 112)
    rx, _ = _pt(1.0, 112)
    return f"""
    <svg viewBox="0 0 300 212" width="100%" style="max-width:430px" role="img"
         aria-label="Deviation {deviation:+.1f} kWh, status {status}">
      <defs><filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
        <feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter></defs>
      <circle class="halo" cx="150" cy="150" r="78" fill="{color}" opacity=".10"/>
      {arcs}
      {ticks}
      <text x="{lx:.0f}" y="174" fill="#8ea3b8" font-size="11" text-anchor="middle">-{span:.0f}</text>
      <text x="150" y="18" fill="#8ea3b8" font-size="11" text-anchor="middle">0</text>
      <text x="{rx:.0f}" y="174" fill="#8ea3b8" font-size="11" text-anchor="middle">+{span:.0f}</text>
      <g class="needle" style="--a:{angle:.1f}deg"><g class="tremble">
        <line x1="150" y1="150" x2="150" y2="50" stroke="{color}" stroke-width="4" stroke-linecap="round" filter="url(#glow)"/>
        <circle cx="150" cy="50" r="5" fill="{color}" filter="url(#glow)"/>
        <circle cx="150" cy="150" r="11" fill="#0c1826" stroke="{color}" stroke-width="4"/>
      </g></g>
      <text class="gval" x="150" y="204" fill="{color}" font-size="28" font-weight="700" text-anchor="middle"
            font-family="Sora, sans-serif">{deviation:+.1f} kWh</text>
    </svg>
    """


def counter(value: float, sign: bool = False) -> str:
    """A number that counts up from 0 using CSS counters (no JavaScript needed)."""
    tenths = int(round(abs(value) * 10))
    prefix = ("+" if value >= 0 else "-") if sign else ""
    return f'{prefix}<span class="cnt" style="--ti:{tenths // 10};--td:{tenths % 10}"></span>'


def bars_html(expected: float, actual: float, threshold: float, color: str) -> str:
    scale = max(expected + threshold, actual, 1.0) * 1.08

    def pct(v: float) -> float:
        return max(0.0, min(100.0, v / scale * 100))

    lo, hi = pct(expected - threshold), pct(expected + threshold)
    return f"""
    <div class="bars">
      <div class="brow">
        <div class="lab"><span>Expected (AI)</span><b>{expected:.1f} kWh</b></div>
        <div class="track"><div class="fill" style="width:{pct(expected):.1f}%;background:{EXPECTED_COLOR}"></div></div>
      </div>
      <div class="brow">
        <div class="lab"><span>Actual (meter)</span><b>{actual:.1f} kWh</b></div>
        <div class="track">
          <div class="band" style="left:{lo:.1f}%;width:{hi - lo:.1f}%"></div>
          <div class="fill" style="width:{pct(actual):.1f}%;background:{color};opacity:.92"></div>
        </div>
        <div class="legend"><em>Green band</em> = safe range (expected ±{threshold:.1f} kWh)</div>
      </div>
    </div>
    """


def context_html(items) -> str:
    top = max(v for _, v, _ in items) or 1.0
    cols = ""
    for i, (label, val, col) in enumerate(items):
        h = max(4.0, val / top * 100)
        cols += (f'<div class="ccol"><div class="cbarwrap"><div class="cb" style="height:{h:.1f}%">'
                 f'<div class="cval">{val:.1f}</div>'
                 f'<div class="cbar" style="background:linear-gradient(180deg,{col},{col}66);animation-delay:{i * 0.1:.1f}s"></div>'
                 f'</div></div><div class="clab">{label}</div></div>')
    return f'<div class="chart">{cols}</div>'


# ------------------------------------------------------------------ model
@st.cache_resource
def load_bundle():
    return joblib.load("models/energy_model.joblib")


bundle = load_bundle()
model = bundle["model"]
FEATURES = bundle["features"]
THRESHOLD = bundle["threshold"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

DEFAULTS = {"hour": 10, "day": "Wed", "temp": 30.0, "occ": 55.0,
            "actual": 61.0, "lag1": 60.0, "lag24": 62.0, "roll": 58.0}
for _k, _v in DEFAULTS.items():
    st.session_state.setdefault(_k, _v)


def predict_expected(temp: float, occ: float, hour: int, day_name: str) -> float:
    d = DAYS.index(day_name)
    row = pd.DataFrame([{"temperature": temp, "occupancy": occ, "hour": hour,
                         "dayofweek": d, "is_weekend": int(d >= 5)}])[FEATURES]
    return float(model.predict(row)[0])


def run_analysis() -> None:
    """Reads the current inputs from session state and stores the result."""
    ss = st.session_state
    expected = predict_expected(ss["temp"], ss["occ"], ss["hour"], ss["day"])
    actual = float(ss["actual"])
    deviation = actual - expected

    if abs(deviation) > THRESHOLD:
        status = "ALERT"
        action = "Check the equipment (AC, heaters, machines) and inform the supervisor."
    elif abs(deviation) > 0.5 * THRESHOLD:
        status = "CHECK"
        action = "Keep monitoring for the next hour. Inspect if it happens again."
    else:
        status = "NORMAL"
        action = "Usage is normal. Operations can continue."

    ss["res"] = {
        "hour": ss["hour"], "day": ss["day"], "expected": expected, "actual": actual,
        "deviation": deviation, "status": status, "action": action,
        "lag1": ss["lag1"], "lag24": ss["lag24"], "roll": ss["roll"],
    }
    ss["run"] = ss.get("run", 0) + 1
    ss.pop("saved", None)


def set_actual(mult: float) -> None:
    """Test helper: sets the meter value to expected x mult, then analyses."""
    ss = st.session_state
    expected = predict_expected(ss["temp"], ss["occ"], ss["hour"], ss["day"])
    ss["actual"] = round(expected * mult, 2)
    run_analysis()


st.markdown(CSS, unsafe_allow_html=True)

# ------------------------------------------------------------------ header
html(f"""
<div class="hero">
  <div class="hero-mark">⚡</div>
  <div class="hero-body">
    <h1>Smart Power Monitor</h1>
    <p>AI predicts how much electricity this hour should use. If the meter drifts too far from that, you get an alert. The supervisor makes the final call.</p>
  </div>
  <div class="hero-pill"><span class="dot"></span>Model online, alerts beyond ±{THRESHOLD:.1f} kWh</div>
  <svg class="trace" viewBox="0 0 1000 22" preserveAspectRatio="none" aria-hidden="true">
    <path d="M0 11 H180 L196 3 L212 19 L228 11 H470 L486 3 L502 19 L518 11 H760 L776 3 L792 19 L808 11 H1000"
          fill="none" stroke="#ffb020" stroke-width="2" stroke-linecap="round" vector-effect="non-scaling-stroke"/>
  </svg>
</div>
""")

# ------------------------------------------------------------------ inputs
c1, c2 = st.columns(2, gap="large")
with c1:
    with st.container(border=True):
        section("Conditions", "What is happening right now")
        st.slider("Hour of day", 0, 23, key="hour")
        st.selectbox("Day of week", DAYS, key="day")
        t1, t2 = st.columns(2)
        t1.number_input("Outside temperature (°C)", min_value=5.0, max_value=45.0, step=0.5, key="temp")
        t2.number_input("Occupancy (people)", min_value=0.0, max_value=100.0, step=1.0, key="occ")

with c2:
    with st.container(border=True):
        section("Meter readings", "Live meter and recent history")
        m1_, m2_ = st.columns(2)
        m1_.number_input("kWh previous hour", min_value=0.0, max_value=300.0, step=0.5, key="lag1")
        m2_.number_input("kWh same hour yesterday", min_value=0.0, max_value=300.0, step=0.5, key="lag24")
        m1_.number_input("Average kWh last 24 hours", min_value=0.0, max_value=300.0, step=0.5, key="roll")
        m2_.number_input("Actual kWh this hour (meter)", min_value=0.0, max_value=300.0, step=0.5, key="actual")
        b1, b2 = st.columns(2)
        b1.button("Set NORMAL test", on_click=set_actual, args=(1.0,), use_container_width=True)
        b2.button("Set SPIKE test (1.6x)", on_click=set_actual, args=(1.6,), use_container_width=True)
        st.caption("NORMAL = meter expected ke barabar. SPIKE = expected x 1.6, ye ALERT dena chahiye.")

st.write("")
st.button("Analyze", type="primary", on_click=run_analysis)

# ------------------------------------------------------------------ results
if "res" in st.session_state:
    r = st.session_state["res"]
    color = COLORS[r["status"]]
    pct_of_limit = abs(r["deviation"]) / THRESHOLD * 100
    st.write("")

    left, right = st.columns([1, 1.1], gap="large")
    with left:
        with st.container(border=True):
            section("Status", f"{r['day']}, {r['hour']:02d}:00")
            html(f'<span class="badge {r["status"]}" data-run="{st.session_state["run"]}">{r["status"]}</span>')
            html(f'<div class="action">{r["action"]}</div>')
            html(f'<div class="gauge-wrap">{gauge_svg(r["deviation"], THRESHOLD, r["status"])}</div>')
    with right:
        with st.container(border=True):
            section("Reading vs expectation", "This hour, in kWh")
            html(f"""
            <div class="tiles" data-run="{st.session_state["run"]}">
              <div class="tile"><small>Expected (AI)</small>
                <div><span class="v" style="color:{EXPECTED_COLOR}">{counter(r['expected'])}</span><span class="u">kWh</span></div></div>
              <div class="tile"><small>Actual (meter)</small>
                <div><span class="v">{counter(r['actual'])}</span><span class="u">kWh</span></div></div>
              <div class="tile"><small>Deviation</small>
                <div><span class="v" style="color:{color}">{counter(r['deviation'], sign=True)}</span><span class="u">kWh</span></div>
                <div class="s">{pct_of_limit:.0f}% of the ±{THRESHOLD:.1f} alert limit</div></div>
            </div>
            """)
            html(bars_html(r["expected"], r["actual"], THRESHOLD, color))

    st.write("")
    with st.container(border=True):
        section("Usage in context", "How this hour compares with recent history, in kWh")
        html(f'<div data-run="{st.session_state["run"]}">' + context_html([
            ("Previous hour", r["lag1"], HISTORY_COLOR),
            ("Same hour yesterday", r["lag24"], HISTORY_COLOR),
            ("24-hour average", r["roll"], HISTORY_COLOR),
            ("Expected (AI)", r["expected"], EXPECTED_COLOR),
            ("Actual (meter)", r["actual"], color),
        ]) + "</div>")

    st.write("")
    with st.container(border=True):
        section("Supervisor decision", "Your decision is logged")
        decision = st.radio("Decision", ["APPROVE", "REJECT", "MODIFY"], horizontal=True, key="dec")
        reason = st.text_input("Reason / feedback (optional)", key="reason")

        if st.button("Save decision"):
            os.makedirs("outputs", exist_ok=True)
            path = "outputs/energy_decisions.csv"
            row = {"timestamp": datetime.now().isoformat(timespec="seconds"),
                   "day": r["day"], "hour": r["hour"],
                   "expected_kwh": round(r["expected"], 2), "actual_kwh": round(r["actual"], 2),
                   "deviation": round(r["deviation"], 2), "status": r["status"],
                   "human_decision": decision, "reason": reason}
            pd.DataFrame([row]).to_csv(path, mode="a", header=not os.path.exists(path), index=False)
            st.session_state["saved"] = True

        if st.session_state.get("saved"):
            st.success("Decision saved to outputs/energy_decisions.csv")

# ------------------------------------------------------------------ history
log_path = "outputs/energy_decisions.csv"
if os.path.exists(log_path):
    with st.expander("Recent decisions"):
        st.dataframe(pd.read_csv(log_path).tail(10).iloc[::-1], hide_index=True)