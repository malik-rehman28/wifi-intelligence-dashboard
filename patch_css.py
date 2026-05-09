"""Patch script: replaces the CSS injection block in wifi.py (lines 28-274)."""
import re

NEW_CSS_BLOCK = '''st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;0,600;1,300;1,400&family=IBM+Plex+Mono:wght@300;400;500&family=Inter:wght@300;400;500&display=swap');

/* ── APP BASE ── */
.stApp {
    background-color: #000000 !important;
    font-family: 'Inter', sans-serif;
    -webkit-font-smoothing: antialiased;
}

/* ── BACKGROUND ── */
[data-testid="stAppViewContainer"] { background-color: #000000 !important; }
[data-testid="stHeader"]           { background: transparent !important; }
#MainMenu, footer, header          { visibility: hidden; }
.block-container                   { padding: 0 2.5rem 4rem; max-width: 1440px; }

/* ── HIGH-CONTRAST TEXT: only scoped selectors, no wildcards ── */
.stMarkdown p, .stMarkdown li, .stMarkdown span, .stMarkdown a  { color: #E0E0E0 !important; }
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4  { color: #FFFFFF !important; }
.stText p                                                         { color: #E0E0E0 !important; }
.stCaption p                                                      { color: #888888 !important; }

/* ── NATIVE METRIC WIDGETS ── */
div[data-testid="stMetricLabel"] p  { color: #AAAAAA !important; font-family: 'IBM Plex Mono', monospace !important; font-size: 0.65rem !important; letter-spacing: 0.1em !important; text-transform: uppercase !important; }
div[data-testid="stMetricValue"]    { color: #FFFFFF !important; font-family: 'Cormorant Garamond', serif !important; font-size: 2rem !important; font-weight: 300 !important; }
div[data-testid="stMetricDelta"]    { color: #90d490 !important; }

/* ── GLASSMORPHISM ON METRIC BLOCKS ── */
div[data-testid="stMetricBlock"] {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(255,255,255,0.09) !important;
    border-radius: 4px !important;
    backdrop-filter: blur(12px) !important;
    padding: 1rem 1.2rem !important;
}

/* ── SIDEBAR ── */
[data-testid="stSidebar"] {
    background: rgba(6,6,6,0.98) !important;
    border-right: 1px solid rgba(255,255,255,0.06) !important;
}
[data-testid="stSidebar"] .stMarkdown p   { color: #CCCCCC !important; }
[data-testid="stSidebar"] label            { color: #AAAAAA !important; }

/* ── WIDGET LABELS ── */
.stSelectbox label, .stSlider label,
.stMultiSelect label, .stTextInput label, .stToggle label {
    color: #AAAAAA !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 0.65rem !important;
    letter-spacing: 0.12em !important;
    text-transform: uppercase !important;
}

/* ── BUTTON ── */
.stButton > button {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(255,255,255,0.14) !important;
    color: #FFFFFF !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 0.65rem !important;
    letter-spacing: 0.1em !important;
    border-radius: 2px !important;
    transition: all 0.25s ease !important;
}
.stButton > button:hover {
    background: rgba(255,255,255,0.09) !important;
    border-color: rgba(200,184,154,0.4) !important;
}

/* ── TABS ── */
.stTabs [data-baseweb="tab-list"] {
    background: transparent !important;
    border-bottom: 1px solid rgba(255,255,255,0.07) !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    color: #888888 !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 0.64rem !important;
    letter-spacing: 0.14em !important;
    text-transform: uppercase !important;
    padding: 10px 22px !important;
    transition: color 0.25s !important;
}
.stTabs [data-baseweb="tab"]:hover   { color: #DDDDDD !important; }
.stTabs [aria-selected="true"] {
    color: #FFFFFF !important;
    background: transparent !important;
    border-bottom: 1px solid rgba(200,184,154,0.8) !important;
}

/* ── SECTION HEADERS (custom .sh class) ── */
.sh {
    font-family: 'Cormorant Garamond', serif !important;
    font-size: 1.1rem !important; font-weight: 300 !important; font-style: italic !important;
    color: #c8b89a !important;
    letter-spacing: 0.04em !important; margin: 2rem 0 0.8rem !important;
    display: flex !important; align-items: center !important; gap: 10px !important;
}
.sh::after {
    content: '' !important; flex: 1 !important; height: 1px !important;
    background: linear-gradient(90deg, rgba(200,184,154,0.22) 0%, transparent 100%) !important;
    margin-left: 10px !important;
}

/* ── CUSTOM KPI CARD ── */
.mini-kpi {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.09);
    border-radius: 2px; padding: 1.1rem 1rem;
    text-align: center; position: relative; overflow: hidden;
    backdrop-filter: blur(10px);
}
.mini-kpi::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 1px;
    background: linear-gradient(90deg, transparent, rgba(200,184,154,0.35), transparent);
}
.mini-kpi-val { font-family: 'Cormorant Garamond', serif; font-size: 1.9rem; font-weight: 300; color: #FFFFFF !important; line-height: 1; }
.mini-kpi-lbl { font-family: 'IBM Plex Mono', monospace; font-size: 0.53rem; color: #888888 !important; text-transform: uppercase; letter-spacing: 0.16em; margin-top: 5px; }

/* ── METRICS ROW ── */
.metric-row { display: flex; gap: 14px; margin: 1.2rem 0; }
.metric-card {
    flex: 1; background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.09);
    border-radius: 2px; padding: 1rem 1.2rem;
    position: relative; overflow: hidden; backdrop-filter: blur(10px);
}
.metric-card::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 1px;
    background: linear-gradient(90deg, transparent, rgba(200,184,154,0.2), transparent);
}
.metric-val { font-family: 'Cormorant Garamond', serif; font-size: 1.7rem; font-weight: 300; color: #FFFFFF !important; line-height: 1; }
.metric-lbl { font-family: 'IBM Plex Mono', monospace; font-size: 0.52rem; color: #888888 !important; text-transform: uppercase; letter-spacing: 0.14em; margin-top: 5px; }

/* ── STATUS PILLS ── */
.pill { display: inline-block; padding: 4px 14px; border-radius: 2px; font-family: 'IBM Plex Mono', monospace; font-size: 0.63rem; letter-spacing: 0.08em; }
.p-green { background: rgba(100,200,100,0.07); color: #90d490 !important; border: 1px solid rgba(100,200,100,0.18); }
.p-red   { background: rgba(200,80,80,0.07);   color: #e09090 !important; border: 1px solid rgba(200,80,80,0.18); }
.p-blue  { background: rgba(200,184,154,0.07); color: #c8b89a !important; border: 1px solid rgba(200,184,154,0.16); }
.p-amber { background: rgba(200,170,80,0.07);  color: #d4b86a !important; border: 1px solid rgba(200,170,80,0.18); }

/* ── TOGGLE PILL ── */
.toggle-pill { display: inline-flex; align-items: center; gap: 10px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 2px; padding: 5px 12px 5px 7px; font-family: 'IBM Plex Mono', monospace; font-size: 0.63rem; color: #CCCCCC !important; }
.toggle-track { width: 34px; height: 18px; border-radius: 2px; position: relative; transition: background 0.3s; }
.toggle-knob  { position: absolute; top: 2px; width: 14px; height: 14px; border-radius: 2px; transition: left 0.3s; }

/* ── BRAND HEADER ── */
.ag-header { padding: 2.5rem 0 1.4rem; border-bottom: 1px solid rgba(255,255,255,0.05); margin-bottom: 0.4rem; }
.ag-brand  { font-family: 'Cormorant Garamond', serif; font-size: 2.6rem; font-weight: 300; color: #FFFFFF !important; line-height: 1.1; }
.ag-brand em { font-style: italic; background: linear-gradient(135deg, #c8b89a, #8a7a5a); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }
.ag-sub { font-family: 'IBM Plex Mono', monospace; font-size: 0.57rem; color: #666666 !important; letter-spacing: 0.2em; text-transform: uppercase; margin-top: 8px; }

/* ── ZERO-G STATUS BAR ── */
.zerog-ctrl { display: flex; align-items: center; gap: 16px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 2px; padding: 8px 18px; backdrop-filter: blur(10px); margin: 0.8rem 0 0.4rem; }
.zerog-label { font-family: 'IBM Plex Mono', monospace; font-size: 0.58rem; color: #AAAAAA !important; letter-spacing: 0.14em; text-transform: uppercase; }
.zerog-active { border-color: rgba(200,180,100,0.35) !important; box-shadow: 0 0 20px rgba(200,180,100,0.04); }

/* ── SIDEBAR CHIPS ── */
.chip { display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid rgba(255,255,255,0.05); padding: 7px 0; font-family: 'IBM Plex Mono', monospace; font-size: 0.68rem; color: #888888 !important; }
.chip-val { color: #CCCCCC !important; font-size: 0.76rem; }

/* ── SIDEBAR WORDMARK ── */
.sidebar-wordmark { font-family: 'Cormorant Garamond', serif; font-size: 1.3rem; font-weight: 300; color: #FFFFFF !important; letter-spacing: 0.04em; margin-bottom: 4px; }
.sidebar-sub      { font-family: 'IBM Plex Mono', monospace; font-size: 0.57rem; color: #555555 !important; letter-spacing: 0.16em; text-transform: uppercase; margin-bottom: 1.6rem; }

/* ── MISC ── */
.stDataFrame { border: 1px solid rgba(255,255,255,0.07) !important; }
hr { border-color: rgba(255,255,255,0.05) !important; }
</style>
""", unsafe_allow_html=True)'''

with open(r'e:\new project tds\wifi.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find start: the st.markdown(""" containing <style>
# and end: the closing """, unsafe_allow_html=True) after </style>
pattern = re.compile(
    r'st\.markdown\("""\s*\n<style>.*?</style>\s*\n""",\s*unsafe_allow_html=True\)',
    re.DOTALL
)

match = pattern.search(content)
if not match:
    print("ERROR: Pattern not found. Check the file manually.")
else:
    new_content = content[:match.start()] + NEW_CSS_BLOCK + content[match.end():]
    with open(r'e:\new project tds\wifi.py', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print(f"SUCCESS: Replaced CSS block ({match.start()}-{match.end()}) with new high-contrast version.")
    print(f"Old length: {len(match.group())} chars, New length: {len(NEW_CSS_BLOCK)} chars")
