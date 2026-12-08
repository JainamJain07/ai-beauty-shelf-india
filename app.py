"""
AI Brand Visibility Tracker: Indian Beauty Market

Premium Streamlit dashboard over the study data.
Run from the project folder:  streamlit run dashboard/app.py
"""
from itertools import combinations
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "powerbi" / "data"          # tidy tables written by src/build_powerbi.py

APPS = ["ChatGPT", "Claude", "Gemini", "Perplexity"]
WEB_APPS = ["ChatGPT", "Perplexity"]
MEMORY_APPS = ["Claude", "Gemini"]

# ------------------------------------------------------------------ palette
TEXT, MUTED, FAINT = "#F5F3FF", "#A6A1C4", "#6E6990"
ROSE, VIOLET, CYAN, AMBER, EMERALD, SLATE = "#FF4F8B", "#8B5CF6", "#22D3EE", "#FBBF24", "#34D399", "#64748B"
APP_COLOURS = {"ChatGPT": EMERALD, "Claude": AMBER, "Gemini": CYAN, "Perplexity": VIOLET}
ORIGIN_COLOURS = {"Indian": ROSE, "Global": VIOLET, "Korean": AMBER, "Unknown": SLATE, "Generic": CYAN}
SITE_COLOURS = {"Retailer": AMBER, "Blog & media": VIOLET, "Brand website": ROSE}
GRID = "rgba(255,255,255,0.06)"

st.set_page_config(page_title="AI Brand Visibility Tracker · Indian Beauty", page_icon="✦", layout="wide",
                   initial_sidebar_state="expanded")

# ------------------------------------------------------------------ styling
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp, button, input, textarea, select {{ font-family: 'Inter', system-ui, sans-serif !important; }}
.stApp {{
  background:
    radial-gradient(1100px 620px at 8% -12%, rgba(139,92,246,.28), transparent 60%),
    radial-gradient(900px 560px at 105% -5%, rgba(255,79,139,.20), transparent 60%),
    radial-gradient(800px 600px at 50% 120%, rgba(34,211,238,.08), transparent 60%),
    linear-gradient(180deg, #070A18 0%, #0B0920 55%, #0A0A1A 100%);
  background-attachment: fixed;
  color: {TEXT};
}}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {{ visibility: hidden; height: 0; }}
.block-container {{ padding: 1.4rem 2.2rem 3rem 2.2rem; max-width: 1500px; }}

/* sidebar */
section[data-testid="stSidebar"] > div:first-child {{
  background: linear-gradient(180deg, rgba(17,14,40,.92), rgba(9,9,26,.92));
  border-right: 1px solid rgba(255,255,255,.07);
}}
section[data-testid="stSidebar"] * {{ color: {TEXT}; }}
.brand {{ display:flex; gap:12px; align-items:center; padding:14px 14px; border-radius:16px;
  background: linear-gradient(135deg, rgba(139,92,246,.22), rgba(255,79,139,.14));
  border:1px solid rgba(255,255,255,.10); margin: 4px 0 22px 0; }}
.brand .logo {{ width:40px; height:40px; border-radius:12px; display:grid; place-items:center; font-weight:800; font-size:18px;
  background: linear-gradient(135deg, {VIOLET}, {ROSE}); box-shadow: 0 8px 24px rgba(255,79,139,.35); color:white; }}
.brand .t1 {{ font-weight:700; font-size:15px; letter-spacing:.2px; }}
.brand .t2 {{ font-size:11.5px; color:{MUTED}; }}
.side-label {{ font-size:10.5px; letter-spacing:1.6px; color:{FAINT}; font-weight:600; margin: 6px 4px 8px 4px; }}

/* sidebar nav: radio as pills */
section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stRadio"]),
section[data-testid="stSidebar"] [data-testid="stRadio"], section[data-testid="stSidebar"] [data-testid="stRadioGroup"],
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div {{ width:100% !important; }}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div {{ display:flex; flex-direction:column; gap:6px; }}
section[data-testid="stSidebar"] div[role="radiogroup"] {{ display:flex; flex-direction:column; gap: 6px; width:100% !important; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {{ width:100% !important; max-width:none !important; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div {{ width:100%; }}
section[data-testid="stSidebar"] div[role="radiogroup"] label {{
  width:100%; box-sizing:border-box; padding: 11px 14px; border-radius: 12px; margin:0;
  background: rgba(255,255,255,.03); border:1px solid rgba(255,255,255,.06);
  transition: all .15s ease; cursor:pointer;
}}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {{ background: rgba(255,255,255,.07); }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child {{ display:none; }}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] {{
  background: linear-gradient(135deg, rgba(139,92,246,.35), rgba(255,79,139,.25));
  border:1px solid rgba(255,79,139,.45); box-shadow: 0 6px 22px rgba(139,92,246,.25);
}}
section[data-testid="stSidebar"] div[role="radiogroup"] label p {{ font-size:14px; font-weight:500; }}
.side-note {{ font-size:12px; color:{MUTED}; line-height:1.55; padding: 12px 14px; border-radius:14px;
  background: rgba(255,255,255,.03); border:1px solid rgba(255,255,255,.06); margin-top: 18px; }}
.side-note b {{ color:{TEXT}; }}

/* glass panels (containers created with key="glass_*") */
[class*="st-key-glass"] {{
  background: linear-gradient(180deg, rgba(255,255,255,.055), rgba(255,255,255,.025));
  border: 1px solid rgba(255,255,255,.08); border-radius: 18px; padding: 16px 18px 8px 18px;
  box-shadow: 0 10px 40px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.05);
  backdrop-filter: blur(14px);
}}
.panel-title {{ font-weight:650; font-size:15px; color:{TEXT}; margin:0; }}
.panel-sub {{ font-size:12px; color:{MUTED}; margin: 2px 0 4px 0; }}

/* hero */
.hero {{ display:flex; justify-content:space-between; align-items:flex-end; gap:24px; margin-bottom: 4px; }}
.hero h1 {{ font-size: 28px; font-weight: 800; letter-spacing:-.4px; margin:0; line-height:1.15;
  background: linear-gradient(90deg, #FFFFFF, #E9D5FF 60%, #FBCFE8); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }}
.hero .sub {{ color:{MUTED}; font-size:13px; margin-top:6px; }}
.chips {{ display:flex; gap:8px; flex-wrap:wrap; }}
.chip {{ font-size:11.5px; font-weight:600; padding:6px 12px; border-radius:999px; color:{TEXT};
  background: rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.10); white-space:nowrap; }}
.chip .dot {{ display:inline-block; width:7px; height:7px; border-radius:50%; margin-right:6px; vertical-align:middle; }}

/* filter widgets */
[data-testid="stWidgetLabel"] p {{ font-size: 11.5px !important; color:{MUTED} !important; font-weight:600; letter-spacing:.3px; }}
div[data-baseweb="select"] > div {{ background: rgba(255,255,255,.04) !important; border:1px solid rgba(255,255,255,.10) !important; border-radius: 12px !important; }}
span[data-baseweb="tag"] {{ background: linear-gradient(135deg, rgba(139,92,246,.55), rgba(255,79,139,.45)) !important; border-radius:8px !important; }}
button[data-variant="pills"] {{ background: rgba(255,255,255,.04) !important; border:1px solid rgba(255,255,255,.12) !important; color:{MUTED} !important; border-radius:999px !important; }}
button[data-variant="pills"][data-selected="true"] {{ background: linear-gradient(135deg, {VIOLET}, {ROSE}) !important; border:1px solid rgba(255,255,255,.18) !important;
  color:white !important; border-radius:999px !important; box-shadow: 0 4px 16px rgba(255,79,139,.30); }}
button[data-variant="pills"] p {{ font-weight:600; font-size:13px; }}
.stDownloadButton button, .stButton button {{
  border-radius: 12px; border:1px solid rgba(255,255,255,.12); background: rgba(255,255,255,.05); color:{TEXT};
  font-weight:600; font-size:13px; padding: 8px 14px; }}
.stDownloadButton button:hover {{ border-color: {ROSE}; color: white; background: rgba(255,79,139,.15); }}

/* KPI cards */
.kpi {{ position:relative; overflow:hidden; border-radius:18px; padding:16px 18px 14px 18px; height:128px;
  background: linear-gradient(180deg, rgba(255,255,255,.06), rgba(255,255,255,.02));
  border:1px solid rgba(255,255,255,.08); box-shadow: 0 10px 34px rgba(0,0,0,.35); }}
.kpi:before {{ content:""; position:absolute; inset:auto -40px -60px auto; width:160px; height:160px; border-radius:50%;
  background: radial-gradient(circle, var(--glow) 0%, transparent 70%); opacity:.35; }}
.kpi .top {{ display:flex; justify-content:space-between; align-items:center; }}
.kpi .label {{ font-size:12px; color:{MUTED}; font-weight:500; }}
.kpi .badge {{ font-size:10px; font-weight:700; letter-spacing:.8px; padding:4px 9px; border-radius:999px;
  color: var(--accent); background: rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.10); }}
.kpi .value {{ font-size:30px; font-weight:800; letter-spacing:-.6px; margin-top:10px; color:{TEXT}; line-height:1.1; }}
.kpi .foot {{ font-size:11.5px; color:{MUTED}; margin-top:6px; }}
.kpi .foot b {{ color: var(--accent); font-weight:700; }}

/* insight tiles */
.insight {{ border-radius:16px; padding:14px 16px; height:100%; min-height:118px;
  background: linear-gradient(135deg, rgba(139,92,246,.10), rgba(255,79,139,.06));
  border:1px solid rgba(255,255,255,.08); }}
.insight .k {{ font-size:10.5px; letter-spacing:1.4px; font-weight:700; color:{ROSE}; }}
.insight .h {{ font-size:14.5px; font-weight:700; color:{TEXT}; margin:6px 0 4px 0; }}
.insight .b {{ font-size:12.5px; color:{MUTED}; line-height:1.5; }}

/* mini cards (per app, per category) */
.mini {{ border-radius:14px; padding:12px 14px; background: rgba(255,255,255,.035); border:1px solid rgba(255,255,255,.08); }}
.mini .a {{ font-size:11px; color:{MUTED}; font-weight:600; letter-spacing:.4px; }}
.mini .b {{ font-size:17px; font-weight:750; color:{TEXT}; margin-top:4px; }}
.mini .c {{ font-size:11.5px; color:{MUTED}; margin-top:2px; }}
.bar {{ height:5px; border-radius:99px; background: rgba(255,255,255,.07); margin-top:8px; overflow:hidden; }}
.bar > span {{ display:block; height:100%; border-radius:99px; background: linear-gradient(90deg, {VIOLET}, {ROSE}); }}

/* answer cards in explorer */
.answer {{ border-radius:16px; padding:14px 16px; background: rgba(255,255,255,.035); border:1px solid rgba(255,255,255,.08); height:100%; }}
.answer .app {{ font-weight:700; font-size:14px; }}
.answer .meta {{ font-size:11px; color:{MUTED}; margin:2px 0 8px 0; }}
.answer ol {{ margin:0 0 8px 18px; padding:0; }}
.answer li {{ font-size:12.5px; color:{TEXT}; margin-bottom:3px; }}
.answer .txt {{ font-size:12px; color:{MUTED}; line-height:1.55; }}

[data-testid="stDataFrame"] {{ border-radius: 14px; overflow:hidden; border:1px solid rgba(255,255,255,.08); }}
div[data-testid="stTextInput"] input {{ background: rgba(255,255,255,.04); border-radius:12px; color:{TEXT}; }}
hr {{ border-color: rgba(255,255,255,.06); }}
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ data
@st.cache_data
def load():
    q = pd.read_csv(DATA / "questions.csv")
    a = pd.read_csv(DATA / "answers.csv").merge(q[["question_id", "category", "language", "question"]], on="question_id")
    bm = pd.read_csv(DATA / "brand_mentions.csv")
    b = pd.read_csv(DATA / "brands.csv")
    c = pd.read_csv(DATA / "citations.csv")
    return q, a, bm, b, c


QUESTIONS, ANSWERS, MENTIONS, BRANDS, CITES = load()
ORIGIN = dict(zip(BRANDS.brand, BRANDS.origin))


# ------------------------------------------------------------------ helpers
def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def glass(key):
    return st.container(key=f"glass_{key}")


def panel_head(title, sub=None):
    st.markdown(f'<div class="panel-title">{title}</div>' + (f'<div class="panel-sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def kpi(label, value, badge, foot, accent=ROSE):
    st.markdown(f"""<div class="kpi" style="--accent:{accent};--glow:{accent}">
      <div class="top"><span class="label">{label}</span><span class="badge">{badge}</span></div>
      <div class="value">{value}</div><div class="foot">{foot}</div></div>""", unsafe_allow_html=True)


def insight(tag, head, body):
    st.markdown(f'<div class="insight"><div class="k">{tag}</div><div class="h">{head}</div><div class="b">{body}</div></div>',
                unsafe_allow_html=True)


def style(fig, h=380, legend=False):
    fig.update_layout(
        height=h, margin=dict(l=8, r=12, t=8, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, system-ui, sans-serif", color=MUTED, size=12), showlegend=legend,
        legend=dict(orientation="h", y=1.08, x=0, font=dict(color=MUTED, size=11), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#1A1535", bordercolor="rgba(255,255,255,.15)", font=dict(color=TEXT, family="Inter")),
        barcornerradius=6,
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor="rgba(0,0,0,0)", tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor="rgba(0,0,0,0)", tickfont=dict(color=TEXT))
    return fig


def show(fig):
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def mention_rates(bm, answers, by=None):
    """Share of answers that mention each brand (brand counted once per answer)."""
    if by is None:
        n = len(answers)
        return (bm.groupby("brand").answer_id.nunique() / n).sort_values(ascending=False) if n else pd.Series(dtype=float)
    hits = bm.merge(answers[["answer_id", by]], on="answer_id").groupby(["brand", by]).answer_id.nunique()
    totals = answers.groupby(by).size()
    return (hits / totals.reindex(hits.index.get_level_values(by)).values).unstack(by)


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown(f"""<div class="brand"><div class="logo">✦</div>
      <div><div class="t1">AI Brand Visibility</div><div class="t2">Tracker · Indian beauty market</div></div></div>""",
                unsafe_allow_html=True)
    st.markdown('<div class="side-label">NAVIGATE</div>', unsafe_allow_html=True)
    page = st.radio("Page", ["◆  Overview", "⇄  AI vs AI", "▦  Categories", "◎  Web vs memory", "☰  Answer explorer", "ⓘ  Method"],
                    label_visibility="collapsed")
    st.markdown(f"""<div class="side-note"><b>The question.</b> Shoppers now ask AI chatbots “best sunscreen for oily skin
      under ₹500” instead of searching Google. The AI's answer is the new store shelf.<br><br>
      <b>The study.</b> 100 real Indian shopper questions (20 in Hinglish), asked to ChatGPT, Claude, Gemini and Perplexity.
      Brands extracted from all 400 answers.</div>""", unsafe_allow_html=True)


# ------------------------------------------------------------------ header + filters (shared by every page)
def header(title, subtitle):
    chips = "".join(f'<span class="chip"><span class="dot" style="background:{APP_COLOURS[a]}"></span>{a}</span>' for a in APPS)
    st.markdown(f"""<div class="hero"><div><h1>{title}</h1><div class="sub">{subtitle}</div></div>
      <div class="chips">{chips}</div></div>""", unsafe_allow_html=True)


def filters():
    with glass("filters"):
        c1, c2, c3, c4, c5 = st.columns([2.6, 1.2, 1.5, 1.2, 1.0], vertical_alignment="bottom")
        apps = c1.pills("AI apps", APPS, default=APPS, selection_mode="multi", key="f_apps") or []
        lang = c2.selectbox("Language", ["All", "English", "Hinglish"], key="f_lang")
        cats = ["All"] + sorted(QUESTIONS.category.unique())
        cat = c3.selectbox("Category", cats, key="f_cat")
        mode = c4.selectbox("Search mode", ["All", "Web search", "Memory"], key="f_mode")
        a = ANSWERS[ANSWERS.app.isin(apps)]
        if lang != "All":
            a = a[a.language == lang]
        if cat != "All":
            a = a[a.category == cat]
        if mode == "Web search":
            a = a[a.app.isin(WEB_APPS)]
        elif mode == "Memory":
            a = a[a.app.isin(MEMORY_APPS)]
        c5.download_button("⇩  Export CSV", a.drop(columns=["answer_text"]).to_csv(index=False).encode(),
                           "ai_brand_visibility_answers.csv", "text/csv", use_container_width=True)
        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    if a.empty:
        st.warning("No answers match these filters. Widen the selection.")
        st.stop()
    bm = MENTIONS[MENTIONS.answer_id.isin(a.answer_id)]
    cit = CITES[CITES.answer_id.isin(a.answer_id)]
    return a, bm, cit


def gap(n=4):
    st.markdown(f"<div style='height:{n}px'></div>", unsafe_allow_html=True)


# ================================================================== pages
def page_overview():
    header("Which Indian beauty brands does AI recommend?",
           "Share of AI answers that recommend each brand · 100 shopper questions × 4 AI apps · Dec 2026")
    a, bm, cit = filters()
    rates = mention_rates(bm, a)
    first = (bm[bm.best_rank == 1].groupby("brand").answer_id.nunique() / len(a)).reindex(rates.index).fillna(0)
    lead, second = rates.index[0], rates.index[1]
    origin_share = bm.brand.map(ORIGIN).value_counts(normalize=True)

    gap(10)
    k = st.columns(5)
    with k[0]:
        kpi("AI answers analysed", f"{len(a):,}", "ANSWERS", f"<b>{a.question_id.nunique()}</b> questions · <b>{a.app.nunique()}</b> apps", VIOLET)
    with k[1]:
        kpi("Brands recommended", f"{bm.brand.nunique():,}", "BRANDS", f"<b>{len(bm)/len(a):.1f}</b> brands per answer", CYAN)
    with k[2]:
        kpi("Most recommended", lead, "LEADER", f"in <b>{pct(rates[lead])}</b> of answers", ROSE)
    with k[3]:
        kpi("Leader's lead", f"{rates[lead] / rates[second]:.1f}×", "GAP", f"vs #2 <b>{second}</b> ({pct(rates[second])})", AMBER)
    with k[4]:
        kpi("Indian brand share", pct(origin_share.get("Indian", 0)), "ORIGIN",
            f"Global <b>{pct(origin_share.get('Global', 0), 0)}</b> · Korean <b>{pct(origin_share.get('Korean', 0), 0)}</b>", EMERALD)

    gap(14)
    left, right = st.columns([1.55, 1], gap="medium")
    with left:
        with glass("top10"):
            panel_head("Top 10 brands on the AI shelf", "Bar = share of answers that mention the brand · ◆ = share where it's the #1 pick")
            top = rates.head(10)[::-1]
            fig = go.Figure(go.Bar(x=top.values, y=top.index, orientation="h",
                                   marker=dict(color=list(range(len(top))), colorscale=[[0, VIOLET], [1, ROSE]], line=dict(width=0)),
                                   text=[pct(v) for v in top.values], textposition="outside", textfont=dict(color=TEXT, size=12),
                                   hovertemplate="<b>%{y}</b><br>Mentioned in %{x:.1%} of answers<extra></extra>"))
            fig.add_trace(go.Scatter(x=first.reindex(top.index).values, y=top.index, mode="markers",
                                     marker=dict(symbol="diamond", size=11, color=AMBER, line=dict(color="#0B0920", width=1.5)),
                                     hovertemplate="<b>%{y}</b><br>#1 pick in %{x:.1%} of answers<extra></extra>"))
            style(fig, 420).update_xaxes(showticklabels=False, showgrid=False, range=[0, top.max() * 1.18])
            show(fig)
    with right:
        with glass("origin"):
            panel_head("Where recommended brands come from", "Share of all brand mentions")
            s = origin_share.reindex([o for o in ORIGIN_COLOURS if o in origin_share.index])
            fig = go.Figure(go.Pie(labels=s.index, values=s.values, hole=.72, sort=False, direction="clockwise",
                                   marker=dict(colors=[ORIGIN_COLOURS[o] for o in s.index], line=dict(color="#0B0920", width=3)),
                                   textinfo="none", hovertemplate="<b>%{label}</b><br>%{percent}<extra></extra>"))
            fig.add_annotation(text=f"<b>{pct(s.get('Indian', 0), 0)}</b><br><span style='font-size:12px;color:{MUTED}'>Indian</span>",
                               showarrow=False, font=dict(size=30, color=TEXT))
            style(fig, 230, legend=True).update_layout(legend=dict(orientation="v", x=1.02, y=0.5))
            show(fig)
        gap(6)
        with glass("sizes"):
            panel_head("Brands named per answer", "How long each app's shortlist is")
            per = a.groupby("app").n_products.mean().reindex([x for x in APPS if x in a.app.unique()]).sort_values()
            fig = go.Figure(go.Bar(x=per.values, y=per.index, orientation="h", marker=dict(color=[APP_COLOURS[x] for x in per.index]),
                                   text=[f"{v:.1f}" for v in per.values], textposition="outside", textfont=dict(color=TEXT),
                                   hovertemplate="%{y}: %{x:.1f} products<extra></extra>"))
            style(fig, 150).update_xaxes(showticklabels=False, showgrid=False, range=[0, per.max() * 1.25])
            show(fig)

    gap(14)
    web = mention_rates(bm, a, "app")
    i = st.columns(4)
    with i[0]:
        insight("FINDING 01", f"{lead} owns the AI shelf",
                f"Mentioned in {pct(rates[lead])} of answers, {rates[lead] / rates[second]:.1f}× the next brand.")
    with i[1]:
        insight("FINDING 02", "Home-grown brands win",
                f"{pct(origin_share.get('Indian', 0), 0)} of mentions go to Indian brands; K-beauty gets just {pct(origin_share.get('Korean', 0), 0)}.")
    with i[2]:
        ov = agreement(a, bm)
        if not ov.empty:
            insight("FINDING 03", "The apps rarely agree",
                    f"Two apps share only {pct(ov.overlap.min(), 0)}–{pct(ov.overlap.max(), 0)} of brands for the same question.")
        else:
            insight("FINDING 03", "Pick two or more apps", "Agreement needs at least two apps in the filter.")
    with i[3]:
        if {"ChatGPT", "Claude"} <= set(web.columns) and "Deconstruct" in web.index:
            d = web.loc["Deconstruct"].fillna(0)
            insight("FINDING 04", "Web search shifts the picks",
                    f"Deconstruct shows up in {pct(d['ChatGPT'], 0)} of ChatGPT's answers vs {pct(d['Claude'], 0)} of Claude's.")
        else:
            insight("FINDING 04", "Web search shifts the picks", "Apps that search the web favour newer D2C brands.")


def agreement(a, bm):
    """Average brand overlap (Jaccard) and same #1 pick for each pair of apps, over the same questions."""
    sets = {(r.app, r.question_id): set() for r in a.itertuples()}
    firsts = {}
    for r in bm.merge(a[["answer_id", "app", "question_id"]], on="answer_id").itertuples():
        sets[(r.app, r.question_id)].add(r.brand)
        if r.best_rank == 1:
            firsts[(r.app, r.question_id)] = r.brand
    apps = [x for x in APPS if x in a.app.unique()]
    rows = []
    for x, y in combinations(apps, 2):
        qs = set(a[a.app == x].question_id) & set(a[a.app == y].question_id)
        if not qs:
            continue
        ov = [len(sets[(x, q)] & sets[(y, q)]) / len(sets[(x, q)] | sets[(y, q)]) for q in qs if sets[(x, q)] | sets[(y, q)]]
        same = sum(firsts.get((x, q)) is not None and firsts.get((x, q)) == firsts.get((y, q)) for q in qs) / len(qs)
        rows.append({"a": x, "b": y, "overlap": sum(ov) / len(ov) if ov else 0, "same_first": same})
    return pd.DataFrame(rows)


def heatmap(df, h, x_title=None):
    z = df.values
    text = [[pct(v, 0) if pd.notna(v) and v > 0 else "" for v in row] for row in z]
    fig = go.Figure(go.Heatmap(z=df.fillna(0).values, x=list(df.columns), y=list(df.index), text=text, texttemplate="%{text}",
                               textfont=dict(color=TEXT, size=12), xgap=4, ygap=4, showscale=False,
                               colorscale=[[0, "#151129"], [0.12, "#231A45"], [0.4, "#4C2F9A"], [0.7, VIOLET], [1, ROSE]],
                               hovertemplate="<b>%{y}</b> · %{x}<br>%{z:.1%} of answers<extra></extra>"))
    style(fig, h).update_yaxes(autorange="reversed", showgrid=False).update_xaxes(side="top", showgrid=False, tickfont=dict(color=TEXT, size=12))
    return fig


def page_aivsai():
    header("AI vs AI", "Same question, different brands — how each app builds its shortlist")
    a, bm, cit = filters()
    apps = [x for x in APPS if x in a.app.unique()]
    by_app = mention_rates(bm, a, "app").reindex(columns=apps)
    top15 = mention_rates(bm, a).head(15).index

    gap(10)
    cols = st.columns(len(apps))
    for c, app in zip(cols, apps):
        aa = a[a.app == app]
        r = mention_rates(bm[bm.answer_id.isin(aa.answer_id)], aa)
        with c:
            st.markdown(f"""<div class="mini"><div class="a"><span class="dot" style="display:inline-block;width:8px;height:8px;border-radius:50%;
              background:{APP_COLOURS[app]};margin-right:6px"></span>{app.upper()} · TOP PICK</div>
              <div class="b">{r.index[0]}</div><div class="c">in {pct(r.iloc[0])} of answers · {aa.n_products.mean():.1f} brands/answer ·
              {'web search' if app in WEB_APPS else 'memory'}</div>
              <div class="bar"><span style="width:{100 * r.iloc[0]:.0f}%"></span></div></div>""", unsafe_allow_html=True)

    gap(14)
    left, right = st.columns([1.15, 1], gap="medium")
    with left:
        with glass("heat_app"):
            panel_head("Brand × app heatmap", "% of each app's answers that mention the brand · top 15 brands")
            show(heatmap(by_app.loc[top15], 560))
    with right:
        ov = agreement(a, bm)
        with glass("agree"):
            panel_head("How much do the apps agree?", "Average brand overlap for the same question (100% = identical lists)")
            if ov.empty:
                st.info("Select at least two apps to compare.")
            else:
                m = pd.DataFrame(index=apps, columns=apps, dtype=float)
                for r in ov.itertuples():
                    m.loc[r.a, r.b] = m.loc[r.b, r.a] = r.overlap
                fig = go.Figure(go.Heatmap(z=m.values, x=apps, y=apps, xgap=4, ygap=4, showscale=False,
                                           text=[[pct(v, 0) if pd.notna(v) else "—" for v in row] for row in m.values],
                                           texttemplate="%{text}", textfont=dict(color=TEXT, size=14),
                                           colorscale=[[0, "#2A1F4F"], [1, ROSE]], zmin=ov.overlap.min() * .8, zmax=ov.overlap.max(),
                                           hovertemplate="%{y} vs %{x}: %{z:.0%} overlap<extra></extra>"))
                style(fig, 250).update_yaxes(autorange="reversed", showgrid=False).update_xaxes(side="top", showgrid=False, tickfont=dict(color=TEXT))
                show(fig)
        gap(6)
        with glass("mix"):
            panel_head("Brand origin mix by app", "Share of each app's brand mentions")
            mix = bm.merge(a[["answer_id", "app"]], on="answer_id").assign(origin=lambda d: d.brand.map(ORIGIN))
            mix = mix.groupby(["app", "origin"]).size().unstack(fill_value=0)
            mix = mix.div(mix.sum(1), axis=0).reindex(apps)
            fig = go.Figure([go.Bar(name=o, y=mix.index, x=mix[o], orientation="h", marker=dict(color=ORIGIN_COLOURS[o]),
                                    text=[pct(v, 0) if v > .06 else "" for v in mix[o]], textposition="inside",
                                    insidetextfont=dict(color="white", size=11),
                                    hovertemplate=f"{o}: %{{x:.1%}}<extra>%{{y}}</extra>")
                             for o in ORIGIN_COLOURS if o in mix.columns])
            style(fig, 230, legend=True).update_layout(barmode="stack", barcornerradius=4, legend_traceorder="normal")
            fig.update_xaxes(showticklabels=False, showgrid=False).update_yaxes(autorange="reversed")
            show(fig)

    if not ov.empty:
        gap(14)
        best, worst = ov.sort_values("overlap").iloc[-1], ov.sort_values("overlap").iloc[0]
        i = st.columns(3)
        with i[0]:
            insight("MOST ALIKE", f"{best.a} & {best.b}", f"{pct(best.overlap, 0)} brand overlap; same #1 pick in {pct(best.same_first, 0)} of questions.")
        with i[1]:
            insight("LEAST ALIKE", f"{worst.a} & {worst.b}", f"Only {pct(worst.overlap, 0)} overlap; same #1 pick in {pct(worst.same_first, 0)} of questions.")
        with i[2]:
            ind = mix.get("Indian", pd.Series(dtype=float))
            if len(ind):
                insight("HOME BIAS", f"{ind.idxmax()} is the most 'Indian'",
                        f"{pct(ind.max(), 0)} of its mentions are Indian brands vs {pct(ind.min(), 0)} for {ind.idxmin()}.")


def page_categories():
    header("Who owns each shelf?", "Brand visibility by product category")
    a, bm, cit = filters()
    by_cat = mention_rates(bm, a, "category")
    cats = sorted(a.category.unique())
    first = bm[bm.best_rank == 1].merge(a[["answer_id", "category"]], on="answer_id")

    gap(10)
    st.markdown('<p class="panel-title" style="margin-bottom:8px">Category winners</p>', unsafe_allow_html=True)
    cols = st.columns(min(len(cats), 8))
    for c, cat in zip(cols, cats):
        col = by_cat[cat].dropna().sort_values(ascending=False)
        with c:
            st.markdown(f"""<div class="mini"><div class="a">{cat.upper()}</div><div class="b">{col.index[0]}</div>
              <div class="c">{pct(col.iloc[0], 0)} of answers</div><div class="bar"><span style="width:{100 * col.iloc[0]:.0f}%"></span></div></div>""",
                        unsafe_allow_html=True)

    gap(14)
    left, right = st.columns([1.45, 1], gap="medium")
    with left:
        with glass("heat_cat"):
            panel_head("Brand × category heatmap", "% of answers in each category that mention the brand · top 15 brands")
            top15 = mention_rates(bm, a).head(15).index
            show(heatmap(by_cat.reindex(index=top15, columns=cats), 560))
    with right:
        with glass("cat_pick"):
            panel_head("Zoom into a category")
            pick = st.selectbox("Category", cats, index=cats.index("Sunscreen") if "Sunscreen" in cats else 0,
                                key="cat_zoom", label_visibility="collapsed")
            col = by_cat[pick].dropna().sort_values(ascending=False).head(10)[::-1]
            f1 = first[first.category == pick].groupby("brand").answer_id.nunique() / max(len(a[a.category == pick]), 1)
            fig = go.Figure(go.Bar(x=col.values, y=col.index, orientation="h",
                                   marker=dict(color=list(range(len(col))), colorscale=[[0, VIOLET], [1, ROSE]]),
                                   text=[pct(v, 0) for v in col.values], textposition="outside", textfont=dict(color=TEXT),
                                   customdata=f1.reindex(col.index).fillna(0).values,
                                   hovertemplate="<b>%{y}</b><br>Mentioned: %{x:.0%}<br>#1 pick: %{customdata:.0%}<extra></extra>"))
            style(fig, 360).update_xaxes(showticklabels=False, showgrid=False, range=[0, col.max() * 1.2])
            show(fig)
            n = a[a.category == pick]
            st.markdown(f"<div class='panel-sub' style='padding-bottom:10px'>{n.question_id.nunique()} questions · {len(n)} answers in {pick.lower()}</div>",
                        unsafe_allow_html=True)


def page_web():
    header("Does searching the web change the answer?", "ChatGPT & Perplexity searched the web · Claude & Gemini answered from memory")
    a, bm, cit = filters()
    web_a, mem_a = a[a.app.isin(WEB_APPS)], a[a.app.isin(MEMORY_APPS)]

    gap(10)
    k = st.columns(4)
    with k[0]:
        kpi("Links cited", f"{len(cit):,}", "CITATIONS", f"<b>{a[a.n_links > 0].shape[0]}</b> answers cite sources", VIOLET)
    with k[1]:
        kpi("Different websites", f"{cit.domain.nunique():,}", "SOURCES", f"top: <b>{cit.domain.value_counts().index[0] if len(cit) else '—'}</b>", CYAN)
    share = cit.site_type.value_counts(normalize=True) if len(cit) else pd.Series(dtype=float)
    with k[2]:
        kpi("Shopping sites", pct(share.get("Retailer", 0), 0), "RETAIL", "of citations go to stores", AMBER)
    with k[3]:
        kpi("Brands' own sites", pct(share.get("Brand website", 0), 0), "OWNED", "of citations are brand websites", ROSE)

    gap(14)
    left, right = st.columns([1.2, 1], gap="medium")
    with left:
        with glass("gap"):
            panel_head("Who gains from web search?", "Mention rate in web-search apps minus memory apps · 15 biggest gaps (pts)")
            if web_a.empty or mem_a.empty:
                st.info("Keep at least one web-search app and one memory app in the filter.")
            else:
                w = mention_rates(bm[bm.answer_id.isin(web_a.answer_id)], web_a)
                m = mention_rates(bm[bm.answer_id.isin(mem_a.answer_id)], mem_a)
                g = (w.reindex(w.index.union(m.index)).fillna(0) - m.reindex(w.index.union(m.index)).fillna(0))
                g = g.reindex(g.abs().sort_values(ascending=False).head(15).index).sort_values()
                fig = go.Figure(go.Bar(x=g.values * 100, y=g.index, orientation="h",
                                       marker=dict(color=[ROSE if v > 0 else VIOLET for v in g.values]),
                                       text=[f"{v * 100:+.1f}" for v in g.values], textposition="outside", textfont=dict(color=TEXT),
                                       hovertemplate="<b>%{y}</b><br>%{x:+.1f} pts<extra></extra>"))
                lim = g.abs().max() * 100 * 1.3
                style(fig, 520).update_xaxes(range=[-lim, lim], zeroline=True, zerolinecolor="rgba(255,255,255,.25)",
                                             ticksuffix=" pts", showgrid=True)
                fig.update_layout(margin=dict(t=30))
                fig.add_annotation(x=lim * .7, y=1.04, yref="paper", text="favoured by web search →", showarrow=False, font=dict(color=ROSE, size=11))
                fig.add_annotation(x=-lim * .7, y=1.04, yref="paper", text="← favoured by memory", showarrow=False, font=dict(color=VIOLET, size=11))
                show(fig)
    with right:
        with glass("sites"):
            panel_head("What kind of sites get cited")
            if len(cit):
                s = cit.site_type.value_counts()
                names = [f"{x}  ·  {v / s.sum():.0%}" for x, v in s.items()]
                fig = go.Figure(go.Pie(labels=names, values=s.values, hole=.72, sort=False,
                                       marker=dict(colors=[SITE_COLOURS[x] for x in s.index], line=dict(color="#0B0920", width=3)),
                                       textinfo="none", hovertemplate="<b>%{label}</b><br>%{value} links<extra></extra>"))
                fig.add_annotation(text=f"<b>{len(cit)}</b><br><span style='font-size:12px;color:{MUTED}'>links</span>",
                                   showarrow=False, font=dict(size=24, color=TEXT))
                style(fig, 220, legend=True).update_layout(legend=dict(orientation="v", x=1.0, y=0.5, font=dict(size=12, color=TEXT)))
                show(fig)
            else:
                st.info("No citations in this selection (memory apps don't cite sources).")
        gap(6)
        with glass("domains"):
            panel_head("Most-cited websites")
            if len(cit):
                d = cit.domain.value_counts().head(8)[::-1]
                fig = go.Figure(go.Bar(x=d.values, y=d.index, orientation="h",
                                       marker=dict(color=[SITE_COLOURS[cit[cit.domain == x].site_type.iloc[0]] for x in d.index]),
                                       text=d.values, textposition="outside", textfont=dict(color=TEXT),
                                       hovertemplate="%{y}: %{x} links<extra></extra>"))
                style(fig, 248).update_xaxes(showticklabels=False, showgrid=False, range=[0, d.max() * 1.18])
                show(fig)

    if not (web_a.empty or mem_a.empty):
        gap(14)
        i = st.columns(3)
        with i[0]:
            insight("WEB SEARCH FAVOURS", ", ".join(g[g > 0].sort_values(ascending=False).index[:3]),
                    "Newer D2C brands gain the most when the AI searches the web, where recent shopping lists and blogs feature them.")
        with i[1]:
            insight("MEMORY FAVOURS", ", ".join(g[g < 0].sort_values().index[:3]),
                    "Without search, the AI leans on long-established names it learned during training.")
        with i[2]:
            if len(cit):
                insight("THE NEW SEO", f"{pct(share.get('Retailer', 0), 0)} of links go to shopping sites",
                        f"{pct(share.get('Blog & media', 0), 0)} go to blogs and listicles and {pct(share.get('Brand website', 0), 0)} to brands' own sites. Being on those pages matters.")


def page_explorer():
    header("Answer explorer", "Read exactly what each AI recommended")
    a, bm, cit = filters()
    gap(10)
    with glass("pick"):
        panel_head("Compare the 4 apps on one question")
        qs = a.drop_duplicates("question_id").sort_values("question_id")
        label = {r.question_id: f"{r.question_id} · {r.question}" for r in qs.itertuples()}
        ids = list(label)
        qid = st.selectbox("Question", ids, index=ids.index("S01") if "S01" in ids else 0, format_func=label.get,
                           key="exp_q", label_visibility="collapsed")
        gap(4)
    gap(10)
    rows = a[a.question_id == qid].set_index("app").reindex([x for x in APPS if x in a.app.unique()]).dropna(subset=["answer_id"])
    cols = st.columns(len(rows))
    for c, (app, r) in zip(cols, rows.iterrows()):
        items = "".join(f"<li>{p.strip()}</li>" for p in str(r.recommended_products).split("•") if p.strip())
        with c:
            st.markdown(f"""<div class="answer"><div class="app" style="color:{APP_COLOURS[app]}">{app}</div>
              <div class="meta">{int(r.n_products)} products · {int(r.n_links)} links · {'web search' if app in WEB_APPS else 'memory'}</div>
              <ol>{items}</ol><div class="txt">{r.answer_text}</div></div>""", unsafe_allow_html=True)

    gap(14)
    with glass("table"):
        panel_head("All answers", "Search any brand, product or question")
        term = st.text_input("Search", placeholder="e.g. Minimalist, sunscreen, Hinglish…", label_visibility="collapsed", key="exp_s")
        t = a[["question_id", "category", "language", "app", "question", "recommended_products"]].rename(columns={
            "question_id": "ID", "category": "Category", "language": "Language", "app": "App",
            "question": "Shopper question", "recommended_products": "Recommended (in order)"})
        if term:
            mask = t.apply(lambda col: col.astype(str).str.contains(term, case=False, regex=False)).any(axis=1)
            t = t[mask]
        st.dataframe(t, hide_index=True, use_container_width=True, height=420,
                     column_config={"Shopper question": st.column_config.TextColumn(width="large"),
                                    "Recommended (in order)": st.column_config.TextColumn(width="large")})
        st.markdown(f"<div class='panel-sub' style='padding-bottom:8px'>{len(t)} answers shown</div>", unsafe_allow_html=True)


def page_method():
    header("How the study was done", "Method, data quality and limitations")
    gap(10)
    steps = [("01", "Questions", "100 real Indian shopper questions across 8 categories, varying skin type, budget (₹), weather and skin tone. 20 are in Hinglish."),
             ("02", "Collection", "Each question asked once to ChatGPT, Claude, Gemini and Perplexity in their consumer apps (Dec 2026): 400 answers."),
             ("03", "Extraction", f"Every recommended product mapped to its brand using a dictionary of names, aliases and spellings: {len(BRANDS)} brands found, 100% of products matched."),
             ("04", "Metrics", "Mention rate (brand counted once per answer), #1-pick rate, brand overlap between apps, origin share, citation sources.")]
    cols = st.columns(4)
    for c, (n, h, b) in zip(cols, steps):
        with c:
            insight(f"STEP {n}", h, b)
    gap(14)
    l, r = st.columns(2, gap="medium")
    with l:
        with glass("quality"):
            panel_head("Data quality")
            st.markdown(f"""<div class="panel-sub" style="font-size:13px;line-height:1.8;padding-bottom:10px">
              • {len(ANSWERS)} answers, no missing or duplicate questions<br>
              • {len(MENTIONS):,} brand mentions across {MENTIONS.brand.nunique()} brands<br>
              • 99.9% of extracted brands verified to appear in the answer text<br>
              • {len(CITES)} cited links from {CITES.domain.nunique()} websites</div>""", unsafe_allow_html=True)
    with r:
        with glass("limits"):
            panel_head("Limitations")
            st.markdown("""<div class="panel-sub" style="font-size:13px;line-height:1.8;padding-bottom:10px">
              • One run per question per app; AI answers vary between runs<br>
              • Asked in batches of 10 per chat to save time<br>
              • Claude and Gemini answered without web search; ChatGPT and Perplexity searched<br>
              • Hinglish sample is small (20 questions), so language differences are indicative only</div>""", unsafe_allow_html=True)


{"◆  Overview": page_overview, "⇄  AI vs AI": page_aivsai, "▦  Categories": page_categories,
 "◎  Web vs memory": page_web, "☰  Answer explorer": page_explorer, "ⓘ  Method": page_method}[page]()
