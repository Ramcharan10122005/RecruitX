import streamlit as st
import os
import html
import json
from datetime import datetime, date
from dotenv import load_dotenv

# Load environment variables BEFORE importing modules that read LLM_PROVIDER/API keys.
load_dotenv()

from utils.resume_parser import extract_resume_text
from utils.candidate_extractor import extract_candidate_info, LLM_PROVIDER
from utils.scoring import score_candidate_against_job, rank_candidates
from utils.export_utils import candidates_to_csv, pipeline_summary_to_csv
from database.database import (
    create_database, save_candidate, get_candidates, get_candidate_by_id,
    save_job, get_jobs, get_job_by_id, delete_job,
    upsert_pipeline_entry, update_pipeline_stage, get_pipeline_for_job,
    get_pipeline_summary, get_recent_activity, PIPELINE_STAGES,
)

# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="RecruitAI | AI Recruitment Copilot",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

create_database()


# ============================================================
# PREMIUM "LIQUID GLASS" CSS
# ============================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=Space+Grotesk:wght@500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI",
                 Roboto, Helvetica, Arial, sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 12% 8%, rgba(56,189,248,.22), transparent 32%),
        radial-gradient(circle at 88% 12%, rgba(45,212,191,.16), transparent 30%),
        radial-gradient(circle at 50% 105%, rgba(14,116,255,.14), transparent 40%),
        radial-gradient(circle at 75% 70%, rgba(103,232,249,.08), transparent 35%),
        linear-gradient(160deg, #030711 0%, #050c1a 45%, #020509 100%);
    color: #f0f9ff;
    position: relative;
}

.stApp::before {
    content: "";
    position: fixed;
    inset: 0;
    z-index: 0;
    pointer-events: none;
    background:
        repeating-linear-gradient(
            115deg,
            rgba(125,211,252,.025) 0px,
            rgba(125,211,252,.025) 2px,
            transparent 2px,
            transparent 90px
        );
    animation: causticDrift 22s linear infinite;
    opacity: .5;
}

/* ==========================================================
   FIX — KEEP ALL STREAMLIT CONTENT ABOVE THE BACKGROUND
   ========================================================== */

[data-testid="stAppViewContainer"] {
    position: relative !important;
    z-index: 1 !important;
}

[data-testid="stAppViewContainer"] > .main {
    position: relative !important;
    z-index: 2 !important;
}

[data-testid="stMainBlockContainer"] {
    position: relative !important;
    z-index: 3 !important;
}

[data-testid="stSidebar"] {
    position: relative !important;
    z-index: 10 !important;
}

@keyframes causticDrift {
    0%   { transform: translate(0, 0); }
    50%  { transform: translate(-30px, 20px); }
    100% { transform: translate(0, 0); }
}

#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header { background: transparent !important; }
::selection { background: rgba(56,189,248,.35); color: #fff; }

.hero, .stat-card, .feature-card, .upload-card, .candidate-card, .ai-card,
.job-card, .pipeline-card, [data-testid="stExpander"], [data-testid="stFileUploaderDropzone"] {
    -webkit-backdrop-filter: blur(24px) saturate(160%);
    backdrop-filter: blur(24px) saturate(160%);
    position: relative;
}

.hero::after, .stat-card::after, .feature-card::after, .upload-card::after,
.candidate-card::after, .ai-card::after, .job-card::after, .pipeline-card::after {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 46%;
    border-radius: inherit;
    background: linear-gradient(180deg, rgba(255,255,255,.14) 0%, rgba(255,255,255,.05) 40%, rgba(255,255,255,0) 100%);
    pointer-events: none;
    z-index: 1;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(6,14,28,.92), rgba(3,8,18,.97)) !important;
    -webkit-backdrop-filter: blur(30px) saturate(160%);
    backdrop-filter: blur(30px) saturate(160%);
    border-right: 1px solid rgba(125,211,252,.14);
    box-shadow: 20px 0 60px rgba(0,0,0,.4), inset -1px 0 rgba(255,255,255,.04);
}

[data-testid="stSidebar"] > div:first-child { padding-top: 25px; }

.sidebar-brand { padding: 10px 18px 25px 18px; }

.brand-icon {
    width: 44px; height: 44px;
    display: flex; align-items: center; justify-content: center;
    border-radius: 15px;
    background: linear-gradient(135deg, #22d3ee, #0ea5e9 55%, #2563eb);
    box-shadow: 0 0 30px rgba(56,189,248,.5), 0 8px 20px rgba(0,0,0,.35),
                inset 0 1px rgba(255,255,255,.55), inset 0 -6px 10px rgba(0,60,120,.35);
    font-size: 21px; font-weight: 800; color: white; margin-bottom: 14px;
}

.brand-title {
    font-family: 'Space Grotesk', 'Inter', sans-serif;
    font-size: 23px; font-weight: 700; letter-spacing: -0.8px;
    background: linear-gradient(90deg, #ffffff, #a5f3fc, #7dd3fc);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}

.brand-subtitle { margin-top: 5px; color: #5b7891; font-size: 12px; }

.sidebar-section {
    margin: 24px 14px 8px 14px; font-size: 10px; font-weight: 800;
    letter-spacing: 1.5px; color: #43607a;
}

.engine-badge {
    padding: 14px; margin: 10px 0; border-radius: 14px;
    font-size: 11px; font-weight: 700; line-height: 1.5;
}
.engine-badge.llm {
    background: rgba(45,212,191,.10); border: 1px solid rgba(45,212,191,.24); color: #5eead4;
}
.engine-badge.rules {
    background: rgba(250,204,21,.08); border: 1px solid rgba(250,204,21,.20); color: #fde68a;
}

.block-container {
    padding-top: 2rem !important; padding-bottom: 4rem !important;
    max-width: 1450px !important; position: relative; z-index: 1;
}

.hero {
    padding: 42px; border-radius: 32px; overflow: hidden;
    background: linear-gradient(160deg, rgba(8,25,45,.55) 0%, rgba(6,18,38,.72) 55%, rgba(3,10,22,.82) 100%);
    border: 1px solid rgba(125,211,252,.22);
    box-shadow: 0 35px 90px rgba(0,0,0,.5), inset 0 1px rgba(255,255,255,.10),
                inset 0 -40px 60px -30px rgba(56,189,248,.10);
    margin-bottom: 28px;
}
.hero::before {
    content: ""; position: absolute; width: 420px; height: 420px;
    right: -140px; top: -190px; background: #22d3ee; opacity: .18;
    filter: blur(110px); border-radius: 50%;
}
.hero-content { position: relative; z-index: 2; }
.hero-badge {
    display: inline-flex; align-items: center; padding: 8px 14px; border-radius: 999px;
    background: rgba(56,189,248,.10); border: 1px solid rgba(125,211,252,.30);
    color: #a5f3fc; font-size: 11px; font-weight: 800; letter-spacing: 1.5px;
    margin-bottom: 20px; box-shadow: inset 0 1px rgba(255,255,255,.15);
}
.hero-title {
    font-family: 'Space Grotesk', 'Inter', sans-serif;
    font-size: clamp(36px, 4.2vw, 58px); line-height: 1.02; font-weight: 700;
    letter-spacing: -2.5px; max-width: 900px; color: white;
}
.hero-title span {
    background: linear-gradient(90deg, #67e8f9, #38bdf8, #93c5fd);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.hero-text { max-width: 720px; margin-top: 18px; color: #8fabc2; font-size: 15px; line-height: 1.75; }

.hero-orb {
    position: absolute; right: 8%; top: 18%; width: 150px; height: 150px; border-radius: 50%;
    background: radial-gradient(circle at 32% 22%, rgba(255,255,255,.85), transparent 22%),
                radial-gradient(circle at 30% 30%, #bae6fd, #38bdf8 42%, #0369a1 72%, #082f49 100%);
    box-shadow: 0 0 80px rgba(56,189,248,.45), inset -12px -12px 30px rgba(0,20,40,.5),
                inset 6px 8px 18px rgba(255,255,255,.35);
    animation: floatOrb 6s ease-in-out infinite;
}
@keyframes floatOrb {
    0%, 100% { transform: translateY(0px) rotate(0deg); }
    50%      { transform: translateY(-16px) rotate(6deg); }
}

.stat-card {
    padding: 22px; min-height: 138px; border-radius: 22px;
    background: linear-gradient(160deg, rgba(15,35,58,.55), rgba(6,16,30,.65));
    border: 1px solid rgba(125,211,252,.16);
    box-shadow: 0 20px 50px rgba(0,0,0,.32), inset 0 1px rgba(255,255,255,.10),
                inset 0 -20px 30px -20px rgba(56,189,248,.08);
    overflow: hidden;
    transition: transform .3s cubic-bezier(.2,.8,.2,1), border-color .3s ease, box-shadow .3s ease;
}
.stat-card:hover {
    transform: translateY(-6px) scale(1.01); border-color: rgba(125,211,252,.35);
    box-shadow: 0 32px 65px rgba(0,0,0,.4), 0 0 35px rgba(56,189,248,.14), inset 0 1px rgba(255,255,255,.14);
}
.stat-glow {
    position: absolute; width: 100px; height: 100px; right: -30px; top: -30px;
    background: #22d3ee; opacity: .12; filter: blur(35px); border-radius: 50%;
}
.stat-label {
    color: #5b7891; font-size: 10px; font-weight: 800; letter-spacing: 1.5px;
    text-transform: uppercase; position: relative; z-index: 2;
}
.stat-value {
    margin-top: 13px; font-family: 'Space Grotesk', 'Inter', sans-serif;
    font-size: 32px; font-weight: 700; letter-spacing: -1px; color: white; position: relative; z-index: 2;
}
.stat-description { margin-top: 8px; font-size: 12px; color: #67e8f9; position: relative; z-index: 2; }

.section-title {
    margin-top: 30px; margin-bottom: 16px; font-family: 'Space Grotesk', 'Inter', sans-serif;
    font-size: 23px; font-weight: 700; letter-spacing: -0.6px; color: white;
}
.section-subtitle { color: #5b7891; font-size: 13px; margin-top: -10px; margin-bottom: 20px; }

.feature-card {
    min-height: 175px; padding: 24px; border-radius: 22px;
    background: linear-gradient(160deg, rgba(13,30,52,.55), rgba(5,13,26,.68));
    border: 1px solid rgba(125,211,252,.14);
    box-shadow: 0 18px 45px rgba(0,0,0,.28), inset 0 1px rgba(255,255,255,.08);
    transition: transform .3s cubic-bezier(.2,.8,.2,1), border .3s ease;
}
.feature-card:hover { transform: translateY(-7px); border-color: rgba(125,211,252,.32); }
.feature-icon {
    width: 46px; height: 46px; display: flex; align-items: center; justify-content: center;
    border-radius: 15px; background: linear-gradient(135deg, rgba(56,189,248,.22), rgba(45,212,191,.14));
    border: 1px solid rgba(125,211,252,.25); font-size: 20px; margin-bottom: 15px;
    box-shadow: inset 0 1px rgba(255,255,255,.18), inset 0 -8px 14px -6px rgba(0,40,80,.4), 0 8px 25px rgba(0,0,0,.25);
}
.feature-title { font-size: 16px; font-weight: 800; color: white; margin-bottom: 8px; }
.feature-text { color: #5b7891; font-size: 13px; line-height: 1.65; }

.upload-card {
    padding: 26px; border-radius: 24px;
    background: linear-gradient(160deg, rgba(13,30,52,.55), rgba(5,13,26,.68));
    border: 1px dashed rgba(103,232,249,.35);
    box-shadow: 0 25px 60px rgba(0,0,0,.32), inset 0 1px rgba(255,255,255,.08);
}
.upload-title { font-size: 17px; font-weight: 800; color: white; margin-bottom: 6px; }
.upload-description { color: #5b7891; font-size: 13px; margin-bottom: 16px; }

.candidate-card, .job-card, .pipeline-card {
    padding: 21px; margin-bottom: 14px; border-radius: 20px;
    background: linear-gradient(160deg, rgba(13,30,52,.52), rgba(5,13,26,.62));
    border: 1px solid rgba(125,211,252,.14);
    box-shadow: 0 16px 40px rgba(0,0,0,.28), inset 0 1px rgba(255,255,255,.07);
    transition: transform .25s ease, border-color .25s ease;
}
.candidate-card:hover, .job-card:hover, .pipeline-card:hover {
    transform: translateY(-4px); border-color: rgba(125,211,252,.32);
}

.candidate-avatar {
    width: 50px; height: 50px; border-radius: 16px; display: flex;
    align-items: center; justify-content: center;
    background: linear-gradient(135deg, #22d3ee, #0ea5e9); color: white;
    font-size: 19px; font-weight: 800;
    box-shadow: 0 10px 30px rgba(14,165,233,.30), inset 0 1px rgba(255,255,255,.4);
}
.candidate-name { font-size: 16px; font-weight: 800; color: white; }
.candidate-email { color: #5b7891; font-size: 12px; margin-top: 3px; }

.status-pill {
    display: inline-block; padding: 6px 11px; border-radius: 999px;
    background: rgba(45,212,191,.10); border: 1px solid rgba(45,212,191,.24);
    color: #5eead4; font-size: 10px; font-weight: 800; letter-spacing: .7px;
}
.status-pill.warn { background: rgba(250,204,21,.08); border-color: rgba(250,204,21,.20); color: #fde68a; }
.status-pill.danger { background: rgba(248,113,113,.08); border-color: rgba(248,113,113,.20); color: #fca5a5; }

.skill-chip {
    display: inline-block; padding: 5px 9px; margin: 5px 5px 0 0; border-radius: 8px;
    background: rgba(56,189,248,.09); border: 1px solid rgba(56,189,248,.16);
    color: #7dd3fc; font-size: 10px;
}
.skill-chip.missing {
    background: rgba(248,113,113,.06); border-color: rgba(248,113,113,.16); color: #fca5a5;
}

.score-bar-track {
    width: 100%; height: 8px; border-radius: 999px; background: rgba(148,163,184,.12);
    overflow: hidden; margin-top: 6px;
}
.score-bar-fill {
    height: 100%; border-radius: 999px;
    background: linear-gradient(90deg, #22d3ee, #0ea5e9);
}

.match-score-big {
    font-family: 'Space Grotesk', 'Inter', sans-serif; font-size: 30px; font-weight: 700; color: white;
}

.ai-card {
    padding: 24px; border-radius: 22px;
    background: linear-gradient(135deg, rgba(14,165,233,.14), rgba(45,212,191,.08), rgba(6,16,30,.75));
    border: 1px solid rgba(125,211,252,.22);
    box-shadow: 0 20px 55px rgba(0,0,0,.32), inset 0 1px rgba(255,255,255,.10);
}
.ai-label { color: #7dd3fc; font-size: 10px; font-weight: 900; letter-spacing: 1.5px; }
.ai-title { margin-top: 7px; color: white; font-size: 19px; font-weight: 800; }
.ai-text { margin-top: 9px; color: #8fabc2; font-size: 13px; line-height: 1.7; }

.stButton > button {
    border-radius: 14px !important; border: 1px solid rgba(125,211,252,.28) !important;
    background: linear-gradient(160deg, rgba(56,189,248,.28), rgba(14,116,255,.16)) !important;
    color: #e0f6ff !important; font-weight: 700 !important;
    transition: all .25s cubic-bezier(.2,.8,.2,1) !important;
    box-shadow: 0 8px 25px rgba(0,0,0,.25) !important, inset 0 1px rgba(255,255,255,.25) !important;
}
.stButton > button:hover {
    transform: translateY(-3px) !important; border-color: rgba(125,211,252,.5) !important;
    box-shadow: 0 14px 38px rgba(56,189,248,.25) !important, inset 0 1px rgba(255,255,255,.35) !important;
}

[data-testid="stFileUploader"] { background: transparent !important; }
[data-testid="stFileUploaderDropzone"] {
    background: rgba(9,22,40,.5) !important; border: 1px dashed rgba(125,211,252,.28) !important;
    border-radius: 18px !important;
}

.stTextInput input, .stTextArea textarea, .stNumberInput input, .stSelectbox [data-baseweb="select"] {
    background: rgba(9,22,40,.6) !important; border: 1px solid rgba(125,211,252,.16) !important;
    border-radius: 14px !important; color: white !important;
}

[data-testid="stExpander"] {
    background: rgba(9,22,40,.5) !important; border: 1px solid rgba(125,211,252,.14) !important;
    border-radius: 18px !important;
}

[data-testid="stMetric"] {
    background: rgba(9,22,40,.5); border: 1px solid rgba(125,211,252,.14); border-radius: 16px; padding: 14px;
}

hr { border-color: rgba(125,211,252,.10) !important; }

::-webkit-scrollbar { width: 8px; }
::-webkit-scrollbar-track { background: #030711; }
::-webkit-scrollbar-thumb { background: #14304a; border-radius: 10px; }
::-webkit-scrollbar-thumb:hover { background: #1e4a6e; }

</style>
""", unsafe_allow_html=True)


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.markdown("""
    <div class="sidebar-brand">
        <div class="brand-icon">✦</div>
        <div class="brand-title">RecruitAI</div>
        <div class="brand-subtitle">AI Recruitment Copilot</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section">WORKSPACE</div>', unsafe_allow_html=True)

    page = st.radio(
        "Navigation",
        ["Dashboard", "Job Requirements", "Resume Analyzer", "Candidates & Ranking",
         "Hiring Pipeline", "Analytics", "About & Ethics"],
        label_visibility="collapsed"
    )

    st.markdown('<div class="sidebar-section">AI ENGINE</div>', unsafe_allow_html=True)

    if LLM_PROVIDER in ("gemini", "openai", "anthropic"):
        st.markdown(f"""
        <div class="engine-badge llm">
            ● &nbsp; LLM Engine Active<br>
            <span style="opacity:.7; font-weight:500;">Provider: {LLM_PROVIDER.title()}</span>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="engine-badge rules">
            ● &nbsp; Rule-Based Engine<br>
            <span style="opacity:.7; font-weight:500;">No API key configured — set LLM_PROVIDER in .env for AI extraction</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <div style="position:fixed; bottom:20px; color:#43607a; font-size:10px;">
        RecruitAI v1.0 · Competition Build
    </div>
    """, unsafe_allow_html=True)


# ============================================================
# SHARED DATA
# ============================================================

try:
    candidates = get_candidates()
except Exception:
    candidates = []

try:
    jobs = get_jobs()
except Exception:
    jobs = []

candidate_count = len(candidates)
job_count = len(jobs)

try:
    pipeline_summary = get_pipeline_summary()
except Exception:
    pipeline_summary = {}

total_in_pipeline = sum(pipeline_summary.values()) if pipeline_summary else 0


def render_score_bar(score, max_score=100):
    pct = max(0, min(100, (score / max_score) * 100))
    color = "#5eead4" if pct >= 70 else ("#fde68a" if pct >= 45 else "#fca5a5")
    return f"""
    <div class="score-bar-track">
        <div class="score-bar-fill" style="width:{pct}%; background:{color};"></div>
    </div>
    """


def render_skill_chips(skills, missing=None):
    missing = missing or []
    chips = ""
    for s in skills:
        chips += f'<span class="skill-chip">{html.escape(str(s))}</span>'
    for m in missing:
        chips += f'<span class="skill-chip missing">missing: {html.escape(str(m))}</span>'
    return chips


# ============================================================
# HERO (shown on every page except deep workflows, for brand consistency)
# ============================================================

PAGE_TAGLINES = {
    "Dashboard": ("AI-POWERED RECRUITMENT PLATFORM", "Recruit smarter.", "Hire better.",
                  "RecruitAI transforms resumes into structured candidate intelligence, "
                  "helping recruiters discover talent, compare candidates, and make faster, "
                  "fairer hiring decisions."),
    "Job Requirements": ("STEP 1 — DEFINE THE ROLE", "Describe the role.", "Let AI screen for it.",
                          "Set required skills, experience range, and education requirements once — "
                          "every resume gets scored against this automatically."),
    "Resume Analyzer": ("STEP 2 — SCREEN CANDIDATES", "Upload a resume.", "Get a full profile in seconds.",
                         "Parses PDF/DOCX resumes, extracts structured candidate data, and scores "
                         "the candidate against your selected job in one step."),
    "Candidates & Ranking": ("STEP 3 — COMPARE & RANK", "See everyone.", "Ranked by fit.",
                              "Every candidate, ranked against the job you choose, with a transparent, "
                              "explainable score breakdown for each."),
    "Hiring Pipeline": ("STEP 4 — MOVE THEM FORWARD", "Track the journey.", "From applied to hired.",
                         "Move candidates through hiring stages and keep the whole team aligned."),
    "Analytics": ("HIRING INTELLIGENCE", "Know your funnel.", "Improve every cycle.",
                  "Pipeline health, skill demand, and screening quality — at a glance."),
    "About & Ethics": ("RESPONSIBLE AI HIRING", "Built to be fair.", "And explainable.",
                       "How RecruitAI handles candidate privacy, bias mitigation, and algorithmic transparency."),
}

badge, title1, title2, subtitle = PAGE_TAGLINES.get(page, PAGE_TAGLINES["Dashboard"])

st.html(f"""
<div class="hero">
    <div class="hero-orb"></div>
    <div class="hero-content">
        <div class="hero-badge">✦ &nbsp; {badge}</div>
        <div class="hero-title">{title1}<br><span>{title2}</span></div>
        <div class="hero-text">{subtitle}</div>
    </div>
</div>
""")


# ============================================================
# TOP-LEVEL STATS (shown on Dashboard + Analytics)
# ============================================================

if page in ("Dashboard", "Analytics"):
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.html(f"""
        <div class="stat-card"><div class="stat-glow"></div>
            <div class="stat-label">Total Candidates</div>
            <div class="stat-value">{candidate_count}</div>
            <div class="stat-description">Profiles in database</div>
        </div>""")
    with col2:
        st.html(f"""
        <div class="stat-card"><div class="stat-glow"></div>
            <div class="stat-label">Open Roles</div>
            <div class="stat-value">{job_count}</div>
            <div class="stat-description">Active job requirements</div>
        </div>""")
    with col3:
        st.html(f"""
        <div class="stat-card"><div class="stat-glow"></div>
            <div class="stat-label">In Pipeline</div>
            <div class="stat-value">{total_in_pipeline}</div>
            <div class="stat-description">Candidate-job pairings</div>
        </div>""")
    with col4:
        engine_label = LLM_PROVIDER.title() if LLM_PROVIDER in ("gemini", "openai", "anthropic") else "Rule-Based"
        st.html(f"""
        <div class="stat-card"><div class="stat-glow"></div>
            <div class="stat-label">Screening Engine</div>
            <div class="stat-value" style="font-size:24px;">{engine_label}</div>
            <div class="stat-description">Always-on fallback enabled</div>
        </div>""")


# ============================================================
# DASHBOARD
# ============================================================

if page == "Dashboard":

    st.html("""
    <div class="section-title">Recruitment Workspace</div>
    <div class="section-subtitle">Everything you need to turn resumes into hiring decisions.</div>
    """)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.html("""
        <div class="feature-card">
            <div class="feature-icon">📄</div>
            <div class="feature-title">Resume Analyzer</div>
            <div class="feature-text">Upload resumes and automatically transform unstructured
            documents into structured candidate profiles.</div>
        </div>""")
    with c2:
        st.html("""
        <div class="feature-card">
            <div class="feature-icon">🎯</div>
            <div class="feature-title">Explainable Matching</div>
            <div class="feature-text">Every candidate is scored against your job requirements with
            a transparent, point-by-point breakdown — no black box.</div>
        </div>""")
    with c3:
        st.html("""
        <div class="feature-card">
            <div class="feature-icon">🏆</div>
            <div class="feature-title">Pipeline Tracking</div>
            <div class="feature-text">Move candidates through hiring stages, from Applied to Hired,
            with a full activity trail.</div>
        </div>""")

    st.html('<div class="section-title">Get Started</div>')

    if job_count == 0:
        st.html("""
        <div class="ai-card">
            <div class="ai-label">AI RECRUITMENT ENGINE</div>
            <div class="ai-title">Start by defining your first job requirement.</div>
            <div class="ai-text">Head to "Job Requirements" to describe the role — required skills,
            experience range, education — so candidate resumes can be scored against it automatically.</div>
        </div>""")
    elif candidate_count == 0:
        st.html("""
        <div class="ai-card">
            <div class="ai-label">AI RECRUITMENT ENGINE</div>
            <div class="ai-title">Now upload your first resume.</div>
            <div class="ai-text">Head to "Resume Analyzer" to upload a candidate resume — the AI
            engine will extract their profile and score them against your open roles.</div>
        </div>""")
    else:
        st.html("""
        <div class="ai-card">
            <div class="ai-label">AI RECRUITMENT ENGINE</div>
            <div class="ai-title">Your recruitment copilot is ready.</div>
            <div class="ai-text">You have candidates and jobs in the system — head to "Candidates &
            Ranking" to see who's the strongest fit for each role.</div>
        </div>""")


# ============================================================
# JOB REQUIREMENTS
# ============================================================

elif page == "Job Requirements":

    st.html("""
    <div class="section-title">Define a Job Requirement</div>
    <div class="section-subtitle">This becomes the yardstick every resume is scored against.</div>
    """)

    with st.form("job_form", clear_on_submit=True):
        colA, colB = st.columns(2)
        with colA:
            title = st.text_input("Job Title *", placeholder="e.g. Backend Engineer (Python)")
            department = st.text_input("Department", placeholder="e.g. Engineering")
            location = st.text_input("Location", placeholder="e.g. Hyderabad / Remote")
            education_requirement = st.text_input(
                "Education Requirement", placeholder="e.g. B.Tech, B.E, BCA"
            )
        with colB:
            exp_min, exp_max = st.slider("Experience Range (years)", 0, 20, (0, 3))
            required_skills = st.text_area(
                "Required Skills (comma separated) *",
                placeholder="python, django, sql, rest api"
            )
            nice_to_have_skills = st.text_area(
                "Nice-to-have Skills (comma separated)",
                placeholder="docker, aws, react"
            )
            notice_period_pref = st.selectbox(
                "Preferred Notice Period", ["Any", "Immediate", "30 Days", "60 Days", "90 Days"]
            )

        description = st.text_area("Role Description", placeholder="Brief description of responsibilities...")

        submitted = st.form_submit_button("✦ Create Job Requirement", use_container_width=True)

        if submitted:
            if not title or not required_skills:
                st.error("Job title and required skills are required.")
            else:
                req_skills_list = [s.strip() for s in required_skills.split(",") if s.strip()]
                nice_skills_list = [s.strip() for s in nice_to_have_skills.split(",") if s.strip()]
                save_job(
                    title, department, location, exp_min, exp_max,
                    req_skills_list, nice_skills_list, education_requirement,
                    description, notice_period_pref
                )
                st.success(f"Job '{title}' created successfully!")
                st.rerun()

    st.html('<div class="section-title">Open Roles</div>')

    if not jobs:
        st.html("""
        <div class="ai-card">
            <div class="ai-label">JOB REQUIREMENTS</div>
            <div class="ai-title">No roles defined yet.</div>
            <div class="ai-text">Create your first job requirement above.</div>
        </div>""")
    else:
        for job in jobs:
            req_skills = json.loads(job.get("required_skills") or "[]")
            nice_skills = json.loads(job.get("nice_to_have_skills") or "[]")

            st.html(f"""
            <div class="job-card">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:16px;">
                    <div>
                        <div class="candidate-name">{html.escape(job['title'])}</div>
                        <div class="candidate-email">{html.escape(job.get('department') or '—')}
                            &nbsp;·&nbsp; {html.escape(job.get('location') or '—')}
                            &nbsp;·&nbsp; {job.get('experience_min', 0)}-{job.get('experience_max', 0)} yrs</div>
                    </div>
                    <div class="status-pill">{len(req_skills)} REQUIRED SKILLS</div>
                </div>
                <div style="margin-top:14px;">{render_skill_chips(req_skills)}</div>
            </div>
            """)

            col_del, _ = st.columns([1, 5])
            with col_del:
                if st.button(f"Delete '{job['title']}'", key=f"del_job_{job['id']}"):
                    delete_job(job["id"])
                    st.rerun()


# ============================================================
# RESUME ANALYZER
# ============================================================

elif page == "Resume Analyzer":

    if not jobs:
        st.warning("Create at least one Job Requirement first, so resumes can be scored on upload.")

    job_options = {f"{j['title']} ({j.get('location') or 'Any location'})": j["id"] for j in jobs}
    selected_job_label = st.selectbox(
        "Score this resume against which job?",
        ["(skip scoring — just extract profile)"] + list(job_options.keys())
    )
    selected_job_id = job_options.get(selected_job_label)

    st.html("""
    <div class="upload-card">
        <div class="upload-title">Upload candidate resume</div>
        <div class="upload-description">PDF and DOCX files are supported. The AI engine will
        extract candidate information automatically.</div>
    </div>
    """)

    uploaded_file = st.file_uploader("Upload resume", type=["pdf", "docx"], label_visibility="collapsed")

    if uploaded_file:
        st.success(f"Resume loaded: {uploaded_file.name}")

        if st.button("✦ Analyze Resume", use_container_width=True):
            with st.spinner("AI engine is analyzing the resume..."):
                try:
                    resume_text = extract_resume_text(uploaded_file)
                    candidate = extract_candidate_info(resume_text)

                    candidate_id = save_candidate(
                        candidate.get("name", ""), candidate.get("email", ""),
                        candidate.get("phone", ""), candidate.get("education", ""),
                        candidate.get("skills", []), candidate.get("experience", ""),
                        candidate.get("projects", ""), candidate.get("certifications", ""),
                        experience_years=candidate.get("experience_years", 0),
                        notice_period=candidate.get("notice_period", ""),
                        current_ctc=candidate.get("current_ctc", ""),
                        expected_ctc=candidate.get("expected_ctc", ""),
                        location=candidate.get("location", ""),
                        resume_filename=uploaded_file.name,
                        raw_text=resume_text,
                        extraction_mode=candidate.get("extraction_mode", "rule_based"),
                    )

                    engine_used = "AI (LLM)" if candidate.get("extraction_mode") == "llm" else "Rule-Based Engine"
                    st.success(f"Resume successfully analyzed using the {engine_used}!")

                    match_result = None
                    if selected_job_id:
                        job = get_job_by_id(selected_job_id)
                        candidate["experience_years"] = candidate.get("experience_years", 0)
                        match_result = score_candidate_against_job(candidate, job)
                        upsert_pipeline_entry(
                            candidate_id, selected_job_id,
                            match_score=match_result["total_score"],
                            score_breakdown=match_result["breakdown"],
                        )

                    st.html(f"""
                    <div class="ai-card">
                        <div class="ai-label">✦ AI ANALYSIS COMPLETE</div>
                        <div class="ai-title">Candidate profile generated</div>
                        <div class="ai-text">The resume has been converted into structured
                        recruitment data and added to the candidate pipeline.</div>
                    </div>
                    """)

                    st.html('<div class="section-title">Extracted Candidate Profile</div>')

                    name = candidate.get("name", "Unknown Candidate")
                    email = candidate.get("email", "Not detected")

                    st.html(f"""
                    <div class="candidate-card">
                        <div style="display:flex; justify-content:space-between; align-items:center; gap:20px;">
                            <div style="display:flex; align-items:center; gap:15px;">
                                <div class="candidate-avatar">{html.escape(name[:1].upper())}</div>
                                <div>
                                    <div class="candidate-name">{html.escape(name)}</div>
                                    <div class="candidate-email">{html.escape(email)}</div>
                                </div>
                            </div>
                            <div class="status-pill">PROFILE READY</div>
                        </div>
                        <div style="margin-top:14px;">{render_skill_chips(candidate.get('skills', []))}</div>
                    </div>
                    """)

                    info1, info2 = st.columns(2)
                    with info1:
                        st.markdown("**Education**"); st.write(candidate.get("education"))
                        st.markdown("**Experience**"); st.write(candidate.get("experience"))
                        st.markdown("**Experience (years)**"); st.write(candidate.get("experience_years"))
                        st.markdown("**Phone**"); st.write(candidate.get("phone"))
                    with info2:
                        st.markdown("**Location**"); st.write(candidate.get("location"))
                        st.markdown("**Notice Period**"); st.write(candidate.get("notice_period"))
                        st.markdown("**Projects**"); st.write(candidate.get("projects"))
                        st.markdown("**Certifications**"); st.write(candidate.get("certifications"))

                    if match_result:
                        st.html('<div class="section-title">Job Match Score</div>')
                        total = match_result["total_score"]
                        st.html(f"""
                        <div class="ai-card">
                            <div style="display:flex; justify-content:space-between; align-items:center;">
                                <div>
                                    <div class="ai-label">MATCH AGAINST SELECTED JOB</div>
                                    <div class="match-score-big">{total} / 100</div>
                                </div>
                                <div class="status-pill">{match_result['verdict'].upper()}</div>
                            </div>
                        </div>
                        """)
                        for key, comp in match_result["breakdown"].items():
                            label = key.replace("_", " ").title()
                            st.markdown(f"**{label}** — {comp['score']}/{comp['max']}")
                            st.html(render_score_bar(comp["score"], comp["max"]))
                            st.caption(comp["detail"])

                except Exception as e:
                    st.error(f"Resume analysis failed: {e}")


# ============================================================
# CANDIDATES & RANKING
# ============================================================

elif page == "Candidates & Ranking":

    if not candidates:
        st.html("""
        <div class="ai-card">
            <div class="ai-label">CANDIDATE DATABASE</div>
            <div class="ai-title">No candidates yet.</div>
            <div class="ai-text">Upload your first resume from the Resume Analyzer to create a candidate profile.</div>
        </div>""")
    else:
        job_options = {f"{j['title']} ({j.get('location') or 'Any location'})": j["id"] for j in jobs}
        rank_mode = st.selectbox(
            "Rank candidates against:",
            ["(show all — no ranking)"] + list(job_options.keys())
        )

        display_candidates = candidates
        selected_job = None

        if rank_mode in job_options:
            selected_job = get_job_by_id(job_options[rank_mode])

            # Deserialize skills for scoring
            for c in candidates:
                c["skills"] = json.loads(c["skills"]) if isinstance(c.get("skills"), str) else c.get("skills", [])

            display_candidates = rank_candidates(candidates, selected_job)

            csv_bytes = candidates_to_csv(display_candidates)
            st.download_button(
                "⬇ Export Ranked List (CSV)", data=csv_bytes,
                file_name=f"candidates_ranked_{selected_job['title'].replace(' ', '_')}.csv",
                mime="text/csv"
            )

        for c in display_candidates:
            skills = c.get("skills", [])
            if isinstance(skills, str):
                skills = json.loads(skills) if skills.startswith("[") else [s.strip() for s in skills.split(",")]

            name = c.get("name", "Unknown")
            first_letter = str(name)[0].upper() if name else "?"

            score_html = ""
            if "match_score" in c:
                verdict_class = "status-pill"
                if c["match_score"] < 45:
                    verdict_class += " danger"
                elif c["match_score"] < 70:
                    verdict_class += " warn"
                score_html = f"""
                <div style="text-align:right;">
                    <div class="match-score-big">{c['match_score']}</div>
                    <div class="{verdict_class}">{c.get('verdict', '')}</div>
                </div>
                """

            st.html(f"""
            <div class="candidate-card">
                <div style="display:flex; justify-content:space-between; align-items:center; gap:20px;">
                    <div style="display:flex; align-items:center; gap:15px;">
                        <div class="candidate-avatar">{html.escape(first_letter)}</div>
                        <div>
                            <div class="candidate-name">{html.escape(str(name))}</div>
                            <div class="candidate-email">{html.escape(str(c.get('email', '')))}
                                &nbsp;·&nbsp; {c.get('experience_years', 0)} yrs
                                &nbsp;·&nbsp; {html.escape(str(c.get('location', '')))}</div>
                        </div>
                    </div>
                    {score_html}
                </div>
                <div style="margin-top:14px;">{render_skill_chips(skills)}</div>
            </div>
            """)

            with st.expander(f"View {name}'s full profile & scoring detail"):
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**Contact**"); st.write(c.get("email")); st.write(c.get("phone"))
                    st.markdown("**Education**"); st.write(c.get("education"))
                    st.markdown("**Notice Period**"); st.write(c.get("notice_period"))
                with col2:
                    st.markdown("**Experience**"); st.write(c.get("experience"))
                    st.markdown("**Projects**"); st.write(c.get("projects"))
                    st.markdown("**Certifications**"); st.write(c.get("certifications"))

                if "score_breakdown" in c:
                    st.markdown("---")
                    st.markdown("**Score Breakdown**")
                    for key, comp in c["score_breakdown"].items():
                        label = key.replace("_", " ").title()
                        st.markdown(f"{label} — {comp['score']}/{comp['max']}")
                        st.html(render_score_bar(comp["score"], comp["max"]))
                        st.caption(comp["detail"])

                if selected_job:
                    add_col, _ = st.columns([1, 3])
                    with add_col:
                        if st.button(f"Add to pipeline for {selected_job['title']}", key=f"pipe_{c['id']}"):
                            upsert_pipeline_entry(
                                c["id"], selected_job["id"],
                                match_score=c.get("match_score", 0),
                                score_breakdown=c.get("score_breakdown", {}),
                            )
                            st.success("Added to hiring pipeline.")


# ============================================================
# HIRING PIPELINE
# ============================================================

elif page == "Hiring Pipeline":

    if not jobs:
        st.html("""
        <div class="ai-card">
            <div class="ai-label">HIRING PIPELINE</div>
            <div class="ai-title">No jobs yet.</div>
            <div class="ai-text">Create a job requirement first, then add candidates to its pipeline
            from the Candidates & Ranking page.</div>
        </div>""")
    else:
        job_options = {f"{j['title']}": j["id"] for j in jobs}
        selected_label = st.selectbox("Select job pipeline:", list(job_options.keys()))
        job_id = job_options[selected_label]

        pipeline_entries = get_pipeline_for_job(job_id)

        if not pipeline_entries:
            st.html("""
            <div class="ai-card">
                <div class="ai-label">PIPELINE</div>
                <div class="ai-title">No candidates in this pipeline yet.</div>
                <div class="ai-text">Rank candidates against this job on the "Candidates & Ranking"
                page, then add them to the pipeline.</div>
            </div>""")
        else:
            for entry in pipeline_entries:
                skills = json.loads(entry["skills"]) if entry.get("skills") else []
                st.html(f"""
                <div class="pipeline-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:16px;">
                        <div>
                            <div class="candidate-name">{html.escape(entry['name'] or 'Unknown')}</div>
                            <div class="candidate-email">{html.escape(entry.get('email') or '')}
                                &nbsp;·&nbsp; Score: {entry.get('match_score', 0)}/100</div>
                        </div>
                        <div class="status-pill">{html.escape(entry['stage'])}</div>
                    </div>
                    <div style="margin-top:12px;">{render_skill_chips(skills)}</div>
                </div>
                """)

                new_stage = st.selectbox(
                    f"Update stage for {entry['name']}",
                    PIPELINE_STAGES,
                    index=PIPELINE_STAGES.index(entry["stage"]) if entry["stage"] in PIPELINE_STAGES else 0,
                    key=f"stage_{entry['id']}"
                )
                if new_stage != entry["stage"]:
                    if st.button(f"Save stage for {entry['name']}", key=f"save_stage_{entry['id']}"):
                        update_pipeline_stage(entry["id"], new_stage)
                        st.rerun()


# ============================================================
# ANALYTICS
# ============================================================

elif page == "Analytics":

    st.html('<div class="section-title">Hiring Funnel</div>')

    if not pipeline_summary:
        st.info("No pipeline activity yet — add candidates to a job pipeline to see funnel analytics.")
    else:
        ordered_stages = [s for s in PIPELINE_STAGES if s in pipeline_summary]

        import pandas as pd

        funnel_df = pd.DataFrame({
            "Stage": ordered_stages,
            "Candidates": [pipeline_summary[stage] for stage in ordered_stages]
        })

        # Custom HTML funnel bars are used instead of st.bar_chart.
        # This avoids Streamlit chart/tooltip DOM elements leaking over other pages.
        max_count = max(funnel_df["Candidates"].tolist() or [1])

        funnel_html = ""
        for stage, count in zip(funnel_df["Stage"], funnel_df["Candidates"]):
            width = max(4, int((count / max_count) * 100))
            funnel_html += f"""
            <div style="margin:12px 0;">
                <div style="display:flex;justify-content:space-between;
                            align-items:center;margin-bottom:6px;">
                    <span style="color:#cbd5e1;font-size:12px;font-weight:700;">
                        {html.escape(str(stage))}
                    </span>
                    <span style="color:#67e8f9;font-size:12px;font-weight:800;">
                        {int(count)}
                    </span>
                </div>
                <div style="height:10px;border-radius:999px;
                            background:rgba(148,163,184,.12);overflow:hidden;">
                    <div style="height:100%;width:{width}%;
                                border-radius:999px;
                                background:linear-gradient(90deg,#22d3ee,#0ea5e9);">
                    </div>
                </div>
            </div>
            """

        st.html(f"""
        <div class="ai-card">
            <div class="ai-label">PIPELINE FUNNEL</div>
            {funnel_html}
        </div>
        """)

        csv_bytes = pipeline_summary_to_csv(pipeline_summary)
        st.download_button("⬇ Export Funnel Data (CSV)", data=csv_bytes,
                            file_name="pipeline_funnel.csv", mime="text/csv")

    st.html('<div class="section-title">Skill Demand vs. Supply</div>')

    if jobs and candidates:
        from collections import Counter

        required_pool = []
        for j in jobs:
            required_pool.extend(json.loads(j.get("required_skills") or "[]"))
        demand_counts = Counter(s.lower() for s in required_pool)

        supply_pool = []
        for c in candidates:
            skills = c.get("skills")
            if isinstance(skills, str):
                skills = json.loads(skills) if skills.startswith("[") else []
            supply_pool.extend(s.lower() for s in (skills or []))
        supply_counts = Counter(supply_pool)

        top_skills = [s for s, _ in demand_counts.most_common(10)] or [s for s, _ in supply_counts.most_common(10)]

        if top_skills:
            import pandas as pd
            df = pd.DataFrame({
                "Skill": top_skills,
                "Required by Jobs": [demand_counts.get(s, 0) for s in top_skills],
                "Candidates with Skill": [supply_counts.get(s, 0) for s in top_skills],
            })

            # Custom HTML skill bars avoid chart DOM/tooltip artifacts
            # appearing when navigating to About & Ethics.
            skill_html = ""

            max_skill_value = max(
                max(df["Required by Jobs"].tolist() or [0]),
                max(df["Candidates with Skill"].tolist() or [0]),
                1
            )

            for _, row in df.iterrows():
                skill = html.escape(str(row["Skill"]))
                required = int(row["Required by Jobs"])
                supply = int(row["Candidates with Skill"])

                required_width = max(3, int((required / max_skill_value) * 100))
                supply_width = max(3, int((supply / max_skill_value) * 100))

                skill_html += f"""
                <div style="margin:16px 0 20px;">
                    <div style="color:#e2e8f0;font-size:12px;font-weight:800;
                                margin-bottom:8px;">
                        {skill}
                    </div>

                    <div style="display:flex;align-items:center;gap:10px;margin-bottom:6px;">
                        <span style="width:105px;color:#7dd3fc;font-size:10px;">
                            Required by Jobs
                        </span>
                        <div style="flex:1;height:8px;border-radius:999px;
                                    background:rgba(148,163,184,.12);overflow:hidden;">
                            <div style="height:100%;width:{required_width}%;
                                        border-radius:999px;
                                        background:linear-gradient(90deg,#22d3ee,#0ea5e9);">
                            </div>
                        </div>
                        <span style="width:24px;text-align:right;color:#fff;
                                     font-size:11px;font-weight:800;">
                            {required}
                        </span>
                    </div>

                    <div style="display:flex;align-items:center;gap:10px;">
                        <span style="width:105px;color:#5eead4;font-size:10px;">
                            Candidates
                        </span>
                        <div style="flex:1;height:8px;border-radius:999px;
                                    background:rgba(148,163,184,.12);overflow:hidden;">
                            <div style="height:100%;width:{supply_width}%;
                                        border-radius:999px;
                                        background:linear-gradient(90deg,#2dd4bf,#14b8a6);">
                            </div>
                        </div>
                        <span style="width:24px;text-align:right;color:#fff;
                                     font-size:11px;font-weight:800;">
                            {supply}
                        </span>
                    </div>
                </div>
                """

            st.html(f"""
            <div class="ai-card">
                <div class="ai-label">SKILL DEMAND VS SUPPLY</div>
                {skill_html}
            </div>
            """)
        else:
            st.info("Add required skills to a job and upload resumes to see this chart.")
    else:
        st.info("Add jobs and candidates to see skill demand vs. supply.")

    st.html('<div class="section-title">Recent Activity</div>')
    activity = get_recent_activity(10)
    if activity:
        for a in activity:
            ts = a["created_at"].split("T")[0] if "T" in a["created_at"] else a["created_at"]
            st.markdown(f"— **{a['action'].replace('_', ' ').title()}**: {a['detail']} · _{ts}_")
    else:
        st.info("No activity recorded yet.")


# ============================================================
# ABOUT & ETHICS
# ============================================================

elif page == "About & Ethics":

    st.html("""
    <div class="ai-card">
        <div class="ai-label">DATA PRIVACY</div>
        <div class="ai-title">How candidate data is handled</div>
        <div class="ai-text">
            Resume text and extracted fields are stored locally in SQLite for this MVP.
            Production hardening path: encrypt PII at rest, add a candidate-facing consent
            flag captured at upload time, and a "delete my data" action that cascades across
            the candidates and pipeline tables (foreign keys are already set up for this).
        </div>
    </div>
    """)

    st.html("""
    <div class="ai-card" style="margin-top:16px;">
        <div class="ai-label">ALGORITHMIC FAIRNESS</div>
        <div class="ai-title">Why the scoring engine is rule-based, not a trained model</div>
        <div class="ai-text">
            The matching algorithm scores candidates only on skills, experience, education, and
            location relative to the job — never demographic data. Every score is broken down
            into its five components with a human-readable explanation, so a recruiter can see
            exactly why a candidate ranked where they did and challenge it if needed. This
            avoids the "black box" bias risk of an opaque ML ranking model trained on
            historical hiring data (which can silently encode past discrimination).
        </div>
    </div>
    """)

    st.html("""
    <div class="ai-card" style="margin-top:16px;">
        <div class="ai-label">RELIABILITY</div>
        <div class="ai-title">Dual-engine extraction (LLM + rule-based fallback)</div>
        <div class="ai-text">
            If an LLM provider is configured, it's used for higher-accuracy extraction on messy
            resume formats. If the API call fails, times out, or no key is configured, the
            system automatically falls back to a deterministic regex/keyword engine — so the
            app keeps working through network issues or quota limits, including live demos.
        </div>
    </div>
    """)


# ============================================================
# FOOTER
# ============================================================

st.markdown("""
<div style="text-align:center; margin-top:50px; padding:22px; color:#334155; font-size:11px;">
    ✦ RecruitAI · AI Recruitment Copilot · Built for smarter, fairer hiring
</div>
""", unsafe_allow_html=True)