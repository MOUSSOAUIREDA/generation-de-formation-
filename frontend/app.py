import html
import importlib
from datetime import datetime

import requests
import streamlit as st

import ai_pages

importlib.reload(ai_pages)
from ai_pages import (
    render_documents_rag_page,
    render_generate_course_page,
    render_generate_missing_visuals_button,
    render_lesson_visual_section,
)

# ============================================================
# FORMAGEN AI - FRONTEND
# ============================================================

st.set_page_config(
    page_title="FormaGen AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_URL = "http://127.0.0.1:8002"
REQUEST_TIMEOUT = 30

# ------------------------- STYLES ---------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

:root {
    --bg: #f6f6f3;
    --surface: #ffffff;
    --sidebar: #efefea;
    --ink: #191918;
    --ink-2: #444440;
    --muted: #6f6f68;
    --border: #e2e2da;
    --border-strong: #cfcfc5;

    --accent: #1d4e4a;
    --accent-hover: #163d3a;
    --accent-soft: #ecf3f2;
    --accent-border: #c4d7d5;

    --ok-bg: #eef6f0;
    --ok-text: #1f5c35;
    --ok-border: #c2decb;

    --warn-bg: #fbf5e8;
    --warn-text: #7c5412;
    --warn-border: #e9d5ac;

    --err-bg: #fbeeee;
    --err-text: #8b2626;
    --err-border: #e7c4c4;
}

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

.stApp {
    background: var(--bg);
    color: var(--ink);
}

#MainMenu, footer {
    visibility: hidden;
}
header[data-testid="stHeader"] {
    background: transparent !important;
}

.block-container {
    max-width: 1180px;
    padding-top: 2.2rem;
    padding-bottom: 3.5rem;
}

h1, h2, h3, h4 {
    font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: var(--ink) !important;
    letter-spacing: -0.02em;
}
h1 { font-weight: 700 !important; font-size: 1.85rem !important; line-height: 1.25 !important; }
h2 { font-weight: 600 !important; font-size: 1.35rem !important; }
h3 { font-weight: 600 !important; font-size: 1.1rem !important; }
h4 { font-weight: 600 !important; font-size: 0.98rem !important; }

/* ---------------- SIDEBAR (light, calm) ---------------- */
[data-testid="stSidebar"] {
    background: var(--sidebar);
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.4rem;
}
[data-testid="stSidebar"] hr {
    border-color: var(--border) !important;
    margin: 0.85rem 0 !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] > div {
    gap: 2px !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label {
    background: transparent !important;
    border-radius: 6px !important;
    padding: 8px 10px !important;
    margin: 0 !important;
    cursor: pointer !important;
    width: 100% !important;
    border: 1px solid transparent !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label > div:first-child {
    display: none !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label p {
    font-size: 0.9rem !important;
    font-weight: 500 !important;
    color: var(--ink-2) !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: rgba(25, 25, 24, 0.045) !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: var(--surface) !important;
    border-color: var(--border) !important;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04) !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {
    color: var(--accent) !important;
    font-weight: 600 !important;
}

/* Sidebar buttons */
[data-testid="stSidebar"] .stButton > button {
    background: transparent !important;
    border: 1px solid var(--border-strong) !important;
    color: var(--ink-2) !important;
    font-weight: 500 !important;
    box-shadow: none !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: var(--surface) !important;
    border-color: var(--ink-2) !important;
    color: var(--ink) !important;
}

/* ---------------- BUTTONS ---------------- */
.stButton > button,
.stFormSubmitButton > button {
    min-height: 38px;
    border-radius: 6px !important;
    border: 1px solid var(--border-strong) !important;
    background: var(--surface) !important;
    color: var(--ink) !important;
    font-weight: 500 !important;
    font-size: 0.88rem !important;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03) !important;
    transition: background 0.12s ease, border-color 0.12s ease !important;
    cursor: pointer !important;
    pointer-events: auto !important;
}
.stButton > button:hover,
.stFormSubmitButton > button:hover {
    border-color: var(--ink-2) !important;
    background: #fafaf8 !important;
    color: var(--ink) !important;
}
.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {
    background: var(--accent) !important;
    border-color: var(--accent) !important;
    color: #ffffff !important;
    box-shadow: none !important;
}
.stButton > button[kind="primary"] p,
.stFormSubmitButton > button[kind="primary"] p {
    color: #ffffff !important;
}
.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover {
    background: var(--accent-hover) !important;
    border-color: var(--accent-hover) !important;
    color: #ffffff !important;
}
.stButton > button:disabled,
.stFormSubmitButton > button:disabled {
    opacity: 0.5 !important;
    cursor: not-allowed !important;
}

/* ---------------- CONTAINERS ---------------- */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    box-shadow: none !important;
    padding: 0.2rem 0.3rem !important;
}

[data-testid="stForm"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    padding: 1.4rem !important;
}

[data-testid="stMetric"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    padding: 0.9rem 1.1rem !important;
}
[data-testid="stMetricLabel"] p {
    color: var(--muted) !important;
    font-size: 0.78rem !important;
    font-weight: 500 !important;
}
[data-testid="stMetricValue"] {
    color: var(--ink) !important;
    font-weight: 700 !important;
    font-size: 1.45rem !important;
}

[data-testid="stExpander"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    margin-bottom: 0.55rem !important;
}
[data-testid="stExpander"] details summary {
    font-weight: 500 !important;
    color: var(--ink) !important;
}

[data-testid="stAlert"] {
    border-radius: 6px !important;
}
[data-testid="stDataFrame"] {
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    overflow: hidden;
}

.stTextInput input,
.stTextArea textarea,
[data-baseweb="select"] > div {
    border-radius: 6px !important;
    border-color: var(--border-strong) !important;
}
.stTextInput input:focus,
.stTextArea textarea:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(29, 78, 74, 0.12) !important;
}

hr {
    border-color: var(--border) !important;
    margin: 1.4rem 0 !important;
}

/* ---------------- CLEAN EDITORIAL COMPONENTS ---------------- */
.sb-brand {
    font-size: 1.05rem;
    font-weight: 700;
    color: var(--ink);
    letter-spacing: -0.02em;
    padding: 0 2px;
}
.sb-brand-sub {
    font-size: 0.76rem;
    color: var(--muted);
    margin-top: 2px;
    padding: 0 2px;
}
.sb-label {
    font-size: 0.72rem;
    font-weight: 600;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin: 4px 0 6px 2px;
}
.sb-org {
    font-size: 0.88rem;
    font-weight: 600;
    color: var(--ink);
    padding: 0 2px;
}
.sb-role {
    font-size: 0.78rem;
    color: var(--muted);
    margin-top: 2px;
    padding: 0 2px;
}
.sb-user {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 4px 2px;
}
.sb-avatar {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: var(--accent);
    color: #ffffff;
    font-size: 0.76rem;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.sb-user-name {
    font-size: 0.86rem;
    font-weight: 600;
    color: var(--ink);
    line-height: 1.2;
}
.sb-user-email {
    font-size: 0.74rem;
    color: var(--muted);
    word-break: break-all;
}

/* Page header */
.ph {
    border-bottom: 1px solid var(--border);
    padding-bottom: 1rem;
    margin-bottom: 1.4rem;
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
}
.ph-title {
    font-size: 1.65rem;
    font-weight: 700;
    color: var(--ink);
    letter-spacing: -0.025em;
    line-height: 1.2;
    margin: 0;
}
.ph-sub {
    color: var(--muted);
    font-size: 0.9rem;
    margin-top: 4px;
}
.ph-meta {
    font-size: 0.8rem;
    color: var(--muted);
    font-weight: 500;
}

/* Breadcrumb */
.crumb {
    font-size: 0.8rem;
    color: var(--muted);
    margin: 0.3rem 0 0.75rem 0;
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    align-items: center;
}
.crumb-active {
    color: var(--ink);
    font-weight: 500;
}

/* Summary stats row */
.stat-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1rem 1.2rem;
}
.stat-label {
    font-size: 0.78rem;
    color: var(--muted);
    font-weight: 500;
}
.stat-value {
    font-size: 1.55rem;
    font-weight: 700;
    color: var(--ink);
    margin-top: 4px;
    line-height: 1.15;
}
.stat-note {
    font-size: 0.76rem;
    color: var(--muted);
    margin-top: 4px;
}

/* Section heading */
.sec-title {
    font-size: 0.96rem;
    font-weight: 600;
    color: var(--ink);
    margin: 0.5rem 0 0.65rem 0;
}

/* Tags */
.tag {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.72rem;
    font-weight: 500;
    border: 1px solid var(--border);
    background: #f3f3ef;
    color: var(--ink-2);
}
.tag-accent {
    background: var(--accent-soft);
    border-color: var(--accent-border);
    color: var(--accent);
}
.tag-ok {
    background: var(--ok-bg);
    border-color: var(--ok-border);
    color: var(--ok-text);
}
.tag-warn {
    background: var(--warn-bg);
    border-color: var(--warn-border);
    color: var(--warn-text);
}

/* Course / list item copy */
.item-meta {
    display: flex;
    gap: 6px;
    align-items: center;
    flex-wrap: wrap;
    margin-bottom: 8px;
}
.item-title {
    font-size: 1rem;
    font-weight: 600;
    color: var(--ink);
    line-height: 1.35;
    margin-bottom: 6px;
}
.item-desc {
    font-size: 0.86rem;
    color: var(--muted);
    line-height: 1.5;
    margin-bottom: 10px;
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
}
.row-head {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 4px;
}
.row-num {
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--accent);
    margin-right: 6px;
    font-variant-numeric: tabular-nums;
}

/* Module heading on quiz page */
.mod-head {
    border-bottom: 1px solid var(--border);
    padding-bottom: 6px;
    margin: 1.6rem 0 0.75rem 0;
    font-size: 1.02rem;
    font-weight: 600;
    color: var(--ink);
}

/* Quiz result banner */
.res-box {
    border-radius: 6px;
    padding: 12px 16px;
    margin: 10px 0 14px 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
}
.res-ok {
    background: var(--ok-bg);
    border: 1px solid var(--ok-border);
    color: var(--ok-text);
}
.res-warn {
    background: var(--warn-bg);
    border: 1px solid var(--warn-border);
    color: var(--warn-text);
}
.res-title { font-weight: 600; font-size: 0.96rem; }
.res-sub { font-size: 0.84rem; margin-top: 2px; }
.res-score { font-weight: 700; font-size: 1.25rem; font-variant-numeric: tabular-nums; }

/* Settings key-value list */
.kv {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 10px 0;
    border-bottom: 1px solid var(--border);
    font-size: 0.88rem;
}
.kv:last-child { border-bottom: none; }
.kv-k { color: var(--muted); }
.kv-v { color: var(--ink); font-weight: 500; text-align: right; }

/* Lesson article header */
.lesson-head {
    border-bottom: 1px solid var(--border);
    padding-bottom: 12px;
    margin-bottom: 18px;
}
.lesson-kicker {
    font-size: 0.76rem;
    font-weight: 600;
    color: var(--accent);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
.lesson-title {
    font-size: 1.55rem;
    font-weight: 700;
    color: var(--ink);
    margin: 4px 0 0 0;
    line-height: 1.25;
}

/* Login */
.login-panel {
    background: var(--accent);
    color: #f4f7f6;
    border-radius: 10px;
    padding: 2.6rem 2.4rem;
    min-height: 410px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
.login-wordmark {
    font-size: 1.1rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #ffffff;
}
.login-h1 {
    font-size: 1.9rem;
    font-weight: 600;
    line-height: 1.24;
    letter-spacing: -0.025em;
    color: #ffffff;
    margin: 0 0 1rem 0;
}
.login-p {
    font-size: 0.94rem;
    line-height: 1.6;
    color: rgba(255, 255, 255, 0.8);
    max-width: 420px;
    margin: 0;
}
.login-foot {
    font-size: 0.78rem;
    color: rgba(255, 255, 255, 0.6);
    border-top: 1px solid rgba(255, 255, 255, 0.16);
    padding-top: 1rem;
}
.login-form-head {
    margin-bottom: 1rem;
}
.login-form-title {
    font-size: 1.35rem;
    font-weight: 700;
    color: var(--ink);
    margin: 0;
}
.login-form-sub {
    font-size: 0.88rem;
    color: var(--muted);
    margin-top: 4px;
}

/* Help notes on generate page */
.note-line {
    font-size: 0.86rem;
    color: var(--muted);
    margin: 0 0 1rem 0;
    line-height: 1.5;
}
</style>
""", unsafe_allow_html=True)


# ------------------------- SESSION --------------------------

DEFAULTS = {
    "token": None,
    "user": None,
    "memberships": [],
    "selected_organization_id": None,
    "selected_course": None,
    "selected_course_title": None,
    "selected_module": None,
    "selected_module_title": None,
    "selected_lesson": None,
    "selected_lesson_title": None,
    "generated_course": None,
    "quiz_results": {},
    "main_navigation": "Tableau de bord",
    "quiz_selected_course": None,
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ------------------------- API HELPERS ----------------------

def auth_headers():
    return {"Authorization": f"Bearer {st.session_state.token}"}


def api_get(endpoint, params=None, timeout=REQUEST_TIMEOUT):
    return requests.get(
        f"{API_URL}{endpoint}",
        headers=auth_headers(),
        params=params,
        timeout=timeout,
    )


def api_post(endpoint, payload=None, params=None, timeout=60):
    return requests.post(
        f"{API_URL}{endpoint}",
        headers=auth_headers(),
        json=payload,
        params=params,
        timeout=timeout,
    )


def api_post_file(endpoint, uploaded_file, timeout=120):
    files = {
        "file": (
            uploaded_file.name,
            uploaded_file.getvalue(),
            uploaded_file.type or "application/octet-stream",
        )
    }
    return requests.post(
        f"{API_URL}{endpoint}",
        headers=auth_headers(),
        files=files,
        timeout=timeout,
    )


def api_delete(endpoint, timeout=REQUEST_TIMEOUT):
    return requests.delete(
        f"{API_URL}{endpoint}",
        headers=auth_headers(),
        timeout=timeout,
    )


def show_api_error(response, context="Erreur API"):
    st.error(f"{context} — HTTP {response.status_code}")
    try:
        detail = response.json()
        if isinstance(detail, (dict, list)):
            st.json(detail)
        else:
            st.write(detail)
    except ValueError:
        st.code(response.text or "Aucun détail fourni par le serveur.")


# ------------------------- UI HELPERS -----------------------

def esc(value):
    return html.escape(str(value or ""))


def get_initials(first_name, last_name):
    f = (first_name or "").strip()[:1].upper()
    l = (last_name or "").strip()[:1].upper()
    return f"{f}{l}" or "FG"


def format_status(status):
    mapping = {
        "draft": ("Brouillon", "tag-warn"),
        "published": ("Publié", "tag-ok"),
        "archived": ("Archivé", "tag"),
    }
    raw = str(status or "").lower().strip()
    return mapping.get(raw, (status or "Non défini", "tag"))


def parse_course_description(description):
    if not description:
        return None, "Aucune description disponible."
    level = None
    objectives = []
    for line in str(description).splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("Niveau :"):
            level = stripped.replace("Niveau :", "", 1).strip()
        elif stripped.startswith("Objectifs :"):
            objectives.append(stripped.replace("Objectifs :", "", 1).strip())
        else:
            objectives.append(stripped)
    text = " ".join(objectives).strip() or "Aucune description disponible."
    return level, text


def render_header(title, subtitle="", meta=None):
    sub_html = f'<div class="ph-sub">{esc(subtitle)}</div>' if subtitle else ""
    meta_html = f'<div class="ph-meta">{esc(meta)}</div>' if meta else ""
    st.markdown(
        f'<div class="ph">'
        f'<div><h1 class="ph-title">{esc(title)}</h1>{sub_html}</div>'
        f'{meta_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_breadcrumb(items):
    parts = []
    for i, item in enumerate(items):
        if i == len(items) - 1:
            parts.append(f'<span class="crumb-active">{esc(item)}</span>')
        else:
            parts.append(f'<span>{esc(item)}</span><span>/</span>')
    st.markdown(f'<div class="crumb">{"".join(parts)}</div>', unsafe_allow_html=True)


def render_stat(label, value, note=""):
    note_html = f'<div class="stat-note">{esc(note)}</div>' if note else ""
    st.markdown(
        f'<div class="stat-card">'
        f'<div class="stat-label">{esc(label)}</div>'
        f'<div class="stat-value">{esc(value)}</div>'
        f'{note_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def reset_navigation():
    st.session_state.selected_course = None
    st.session_state.selected_course_title = None
    st.session_state.selected_module = None
    st.session_state.selected_module_title = None
    st.session_state.selected_lesson = None
    st.session_state.selected_lesson_title = None


def navigate_to(page):
    st.session_state.main_navigation = page


def back_to_modules():
    st.session_state.selected_module = None
    st.session_state.selected_module_title = None
    st.session_state.selected_lesson = None
    st.session_state.selected_lesson_title = None


def open_course(course_id, course_title):
    st.session_state.selected_course = course_id
    st.session_state.selected_course_title = course_title
    st.session_state.selected_module = None
    st.session_state.selected_module_title = None
    st.session_state.selected_lesson = None
    st.session_state.selected_lesson_title = None
    st.session_state.main_navigation = "Mes formations"


def open_generated_course(course_id, course_title):
    open_course(course_id, course_title)


def open_generate_from_doc(doc_id):
    st.session_state["rag_preselected_doc_id"] = doc_id
    st.session_state["rag_doc_source_mode"] = "Choisir un document existant"
    st.session_state["rag_selected_doc_id"] = doc_id
    st.session_state.main_navigation = "Générer une formation"


def back_to_lessons():
    st.session_state.selected_lesson = None
    st.session_state.selected_lesson_title = None


def change_organization():
    reset_navigation()
    st.session_state.generated_course = None
    st.session_state.quiz_results = {}
    st.session_state.quiz_selected_course = None


def logout():
    for key in (
        "token",
        "user",
        "selected_organization_id",
        "generated_course",
        "quiz_selected_course",
    ):
        st.session_state[key] = None
    st.session_state.memberships = []
    st.session_state.quiz_results = {}
    st.session_state.main_navigation = "Tableau de bord"
    reset_navigation()


def format_datetime(value):
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return str(value)


def display_quiz_result(result):
    score = result.get("score", 0)
    passed = result.get("passed", False)
    passing_score = result.get("passing_score", 70)

    box_cls = "res-ok" if passed else "res-warn"
    title = "Évaluation réussie" if passed else "Seuil non atteint"
    sub = (
        "Les notions de cette leçon sont validées."
        if passed
        else "Consultez la correction ci-dessous avant de réessayer."
    )
    st.markdown(
        f'<div class="res-box {box_cls}">'
        f'<div><div class="res-title">{esc(title)}</div>'
        f'<div class="res-sub">{esc(sub)}</div></div>'
        f'<div class="res-score">{esc(score)} / 100</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Score obtenu", f"{score}/100")
    c2.metric("Seuil requis", f"{passing_score}/100")
    c3.metric(
        "Points",
        f"{result.get('earned_points', 0)} / {result.get('total_points', 0)}",
    )

    corrections = result.get("corrections", [])
    if not corrections:
        st.info("Aucune correction détaillée n'a été retournée par le serveur.")
        return

    st.markdown("#### Correction")
    for i, correction in enumerate(corrections, start=1):
        correct = correction.get("is_correct", False)
        question = correction.get("question_content", f"Question {i}")
        status_mark = "Correct" if correct else "À revoir"
        with st.expander(
            f"Question {i} — {question} ({status_mark})",
            expanded=False,
        ):
            st.caption(
                f"Points : {correction.get('points_earned', 0)} / "
                f"{correction.get('points_possible', 0)}"
            )
            selected_ids = {str(x) for x in correction.get("selected_answer_ids", [])}
            for answer in correction.get("answers", []):
                answer_id = str(answer.get("id", ""))
                content = answer.get("content", "Proposition")
                is_correct = answer.get("is_correct", False)
                selected = answer_id in selected_ids
                if is_correct and selected:
                    st.success(f"Bonne réponse (votre choix) : {content}")
                elif is_correct:
                    st.success(f"Bonne réponse : {content}")
                elif selected:
                    st.error(f"Votre réponse : {content}")
                else:
                    st.write(f"— {content}")
                explanation = answer.get("explanation")
                if explanation:
                    st.caption(explanation)


# ============================================================
# LOGIN
# ============================================================

if not st.session_state.token:
    st.write("")
    st.write("")
    left, right = st.columns([1.05, 0.95], gap="large")
    with left:
        st.markdown(
            """
            <div class="login-panel">
                <div class="login-wordmark">FormaGen AI</div>
                <div>
                    <h1 class="login-h1">Concevez et diffusez vos formations internes sans friction.</h1>
                    <p class="login-p">
                        Centralisez vos parcours pédagogiques, générez vos contenus de cours
                        et suivez les évaluations de vos équipes dans un espace commun.
                    </p>
                </div>
                <div class="login-foot">Espace réservé aux entreprises et à leurs collaborateurs.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        st.write("")
        with st.container(border=True):
            st.markdown(
                """
                <div class="login-form-head">
                    <h2 class="login-form-title">Se connecter</h2>
                    <div class="login-form-sub">Entrez vos identifiants pour accéder à votre espace.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.form("login_form"):
                email = st.text_input("Adresse e-mail", placeholder="prenom.nom@entreprise.com")
                password = st.text_input("Mot de passe", type="password", placeholder="Votre mot de passe")
                st.write("")
                submitted = st.form_submit_button(
                    "Connexion",
                    type="primary",
                    use_container_width=True,
                )

        if submitted:
            if not email.strip() or not password:
                st.warning("Saisissez votre adresse e-mail et votre mot de passe.")
            else:
                try:
                    response = requests.post(
                        f"{API_URL}/auth/login",
                        json={"email": email.strip(), "password": password},
                        timeout=20,
                    )
                    if response.status_code == 200:
                        st.session_state.token = response.json()["access_token"]
                        st.session_state.user = None
                        st.session_state.memberships = []
                        st.session_state.selected_organization_id = None
                        st.session_state.quiz_results = {}
                        st.session_state.main_navigation = "Tableau de bord"
                        reset_navigation()
                        st.rerun()
                    else:
                        show_api_error(response, "Connexion refusée")
                except requests.RequestException as exc:
                    st.error(f"Impossible de contacter le backend : {exc}")


# ============================================================
# AUTHENTICATED APPLICATION
# ============================================================

else:
    # Current user
    try:
        me_response = api_get("/auth/me", timeout=15)
        if me_response.status_code != 200:
            logout()
            st.warning("Votre session a expiré. Connectez-vous à nouveau.")
            st.rerun()
        st.session_state.user = me_response.json()
    except requests.RequestException as exc:
        st.error(f"Impossible de contacter FastAPI : {exc}")
        st.stop()

    user = st.session_state.user or {}

    # Memberships / organizations
    try:
        memberships_response = api_get("/memberships/mine")
        if memberships_response.status_code != 200:
            show_api_error(memberships_response, "Chargement des organisations impossible")
            st.stop()
        memberships = memberships_response.json()
        if not isinstance(memberships, list):
            st.error("La réponse des organisations n'a pas le format attendu.")
            st.stop()
        st.session_state.memberships = memberships
    except requests.RequestException as exc:
        st.error(f"Erreur de connexion : {exc}")
        st.stop()

    memberships = st.session_state.memberships

    if not memberships:
        render_header(
            "Bienvenue sur FormaGen AI",
            "Votre compte n'appartient actuellement à aucune organisation.",
        )
        st.info("Demandez à un directeur de vous ajouter à son entreprise.")
        st.button("Déconnexion", type="primary", on_click=logout)
        st.stop()

    organization_options = {
        m.get("id"): m.get("name")
        for m in memberships
        if m.get("id") and m.get("name")
    }
    if not organization_options:
        st.error("Aucune organisation valide n'a été trouvée.")
        st.stop()

    if st.session_state.selected_organization_id not in organization_options:
        st.session_state.selected_organization_id = next(iter(organization_options))
        reset_navigation()

    organization_id = st.session_state.selected_organization_id
    selected_membership = next(
        (m for m in memberships if m.get("id") == organization_id),
        None,
    )
    role = (selected_membership or {}).get("role", "")
    is_admin = role == "company_admin"
    role_label = "Directeur" if is_admin else "Employé"

    first_name = user.get("first_name") or ""
    last_name = user.get("last_name") or ""
    full_name = f"{first_name} {last_name}".strip() or "Utilisateur"
    initials = get_initials(first_name, last_name)

    # Sidebar
    with st.sidebar:
        st.markdown(
            '<div class="sb-brand">FormaGen AI</div>'
            '<div class="sb-brand-sub">Gestion de formations</div>',
            unsafe_allow_html=True,
        )
        st.divider()

        st.markdown('<div class="sb-label">Organisation</div>', unsafe_allow_html=True)
        if len(organization_options) > 1:
            st.selectbox(
                "Organisation active",
                options=list(organization_options.keys()),
                format_func=lambda oid: organization_options[oid],
                key="selected_organization_id",
                on_change=change_organization,
                label_visibility="collapsed",
            )
        else:
            st.markdown(
                f'<div class="sb-org">{esc(next(iter(organization_options.values())))}</div>',
                unsafe_allow_html=True,
            )
        st.markdown(f'<div class="sb-role">{esc(role_label)}</div>', unsafe_allow_html=True)

        st.divider()
        st.markdown('<div class="sb-label">Menu</div>', unsafe_allow_html=True)
        navigation_options = [
            "Tableau de bord",
            "Mes formations",
            "Quiz",
            "Paramètres",
        ]
        if is_admin:
            navigation_options.insert(2, "Générer une formation")
            navigation_options.insert(3, "Documents (RAG)")

        if st.session_state.main_navigation not in navigation_options:
            st.session_state.main_navigation = "Tableau de bord"

        page = st.radio(
            "Navigation",
            navigation_options,
            key="main_navigation",
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown(
            f'<div class="sb-user">'
            f'<div class="sb-avatar">{esc(initials)}</div>'
            f'<div style="min-width:0;">'
            f'<div class="sb-user-name">{esc(full_name)}</div>'
            f'<div class="sb-user-email">{esc(user.get("email", ""))}</div>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.write("")
        st.button("Déconnexion", use_container_width=True, on_click=logout)

    organization_id = st.session_state.selected_organization_id
    organization_name = organization_options[organization_id]

    # --------------------------------------------------------
    # DASHBOARD
    # --------------------------------------------------------
    if page == "Tableau de bord":
        try:
            courses_response = api_get(f"/organizations/{organization_id}/courses/")
            if courses_response.status_code == 200:
                dashboard_courses = [
                    c for c in courses_response.json()
                    if c.get("title") and c["title"].strip().lower() != "string"
                ]
                course_count = len(dashboard_courses)
            else:
                dashboard_courses = []
                course_count = 0
                show_api_error(courses_response, "Statistiques indisponibles")
        except requests.RequestException as exc:
            dashboard_courses = []
            course_count = 0
            st.error(f"Erreur de connexion : {exc}")

        render_header(
            f"Bonjour {first_name or full_name}",
            "Vue d'ensemble de vos formations et évaluations.",
            meta=f"{organization_name} · {role_label}",
        )

        a, b, c = st.columns(3)
        with a:
            render_stat("Formations", course_count, "Accessibles dans cet espace")
        with b:
            render_stat("Organisations", len(organization_options), "Rattachées à votre compte")
        with c:
            render_stat(
                "Profil",
                role_label,
                "Administration complète" if is_admin else "Accès apprenant",
            )

        st.write("")
        st.markdown('<div class="sec-title">Actions rapides</div>', unsafe_allow_html=True)
        action_cols = st.columns(3 if is_admin else 2)
        with action_cols[0]:
            with st.container(border=True):
                st.markdown("#### Mes formations")
                st.caption("Parcourez vos modules et lisez vos leçons.")
                st.button(
                    "Ouvrir",
                    key="dash_courses",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("Mes formations",),
                )
        with action_cols[1]:
            with st.container(border=True):
                st.markdown("#### Quiz et évaluations")
                st.caption("Passez vos quiz et suivez les résultats.")
                st.button(
                    "Ouvrir",
                    key="dash_quiz",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("Quiz",),
                )
        if is_admin:
            with action_cols[2]:
                with st.container(border=True):
                    st.markdown("#### Nouvelle formation")
                    st.caption("Préparez un programme complet avec l'IA.")
                    st.button(
                        "Générer une formation",
                        key="dash_generate",
                        type="primary",
                        use_container_width=True,
                        on_click=navigate_to,
                        args=("Générer une formation",),
                    )

        if dashboard_courses:
            st.write("")
            st.markdown('<div class="sec-title">Formations disponibles</div>', unsafe_allow_html=True)
            cols = st.columns(2)
            for idx, course in enumerate(dashboard_courses[:4]):
                level, summary = parse_course_description(course.get("description"))
                status_text, status_cls = format_status(course.get("status"))
                level_html = f'<span class="tag tag-accent">{esc(level)}</span>' if level else ""
                with cols[idx % 2]:
                    with st.container(border=True):
                        st.markdown(
                            f'<div class="item-meta">'
                            f'{level_html}'
                            f'<span class="tag {status_cls}">{esc(status_text)}</span>'
                            f'</div>'
                            f'<div class="item-title">{esc(course.get("title"))}</div>'
                            f'<div class="item-desc">{esc(summary)}</div>',
                            unsafe_allow_html=True,
                        )
                        st.button(
                            "Consulter →",
                            key=f"dash_open_{course['id']}",
                            on_click=open_course,
                            args=(course["id"], course["title"]),
                        )

    # --------------------------------------------------------
    # COURSES
    # --------------------------------------------------------
    elif page == "Mes formations":
        if not st.session_state.selected_course:
            render_header(
                "Mes formations",
                "Catalogue des parcours disponibles dans votre entreprise.",
                meta=organization_name,
            )

            try:
                response = api_get(f"/organizations/{organization_id}/courses/")
                if response.status_code != 200:
                    show_api_error(response, "Chargement des formations impossible")
                else:
                    courses = [
                        x for x in response.json()
                        if x.get("title") and x["title"].strip().lower() != "string"
                    ]
                    if not courses:
                        st.info("Aucune formation n'est disponible pour le moment.")
                    else:
                        st.caption(f"{len(courses)} formation(s)")
                        cols = st.columns(2)
                        for index, course in enumerate(courses):
                            level, summary = parse_course_description(course.get("description"))
                            status_text, status_cls = format_status(course.get("status"))
                            level_html = (
                                f'<span class="tag tag-accent">{esc(level)}</span>'
                                if level
                                else ""
                            )
                            with cols[index % 2]:
                                with st.container(border=True):
                                    st.markdown(
                                        f'<div class="item-meta">'
                                        f'{level_html}'
                                        f'<span class="tag {status_cls}">{esc(status_text)}</span>'
                                        f'</div>'
                                        f'<div class="item-title">{esc(course["title"])}</div>'
                                        f'<div class="item-desc">{esc(summary)}</div>',
                                        unsafe_allow_html=True,
                                    )
                                    if st.button(
                                        "Consulter la formation",
                                        key=f"open_course_{course['id']}",
                                        type="primary",
                                        use_container_width=True,
                                    ):
                                        st.session_state.selected_course = course["id"]
                                        st.session_state.selected_course_title = course["title"]
                                        back_to_modules()
                                        st.rerun()
            except requests.RequestException as exc:
                st.error(f"Impossible de contacter le backend : {exc}")

        elif not st.session_state.selected_module:
            course_id = st.session_state.selected_course
            course_title = st.session_state.selected_course_title or "Formation"
            if st.button("← Formations", key="back_courses"):
                reset_navigation()
                st.rerun()
            render_breadcrumb(["Mes formations", course_title])
            render_header(course_title, "Sélectionnez un module pour voir ses leçons.")
            if is_admin:
                render_generate_missing_visuals_button(
                    organization_id=organization_id,
                    course_id=course_id,
                    api_post=api_post,
                    show_api_error=show_api_error,
                )

            try:
                response = api_get(
                    f"/organizations/{organization_id}/courses/{course_id}/modules/"
                )
                if response.status_code != 200:
                    show_api_error(response, "Chargement des modules impossible")
                else:
                    modules = sorted(response.json(), key=lambda x: x.get("position", 0))
                    if not modules:
                        st.info("Cette formation ne contient aucun module.")
                    for module in modules:
                        pos = module.get("position", "")
                        pos_str = f"{int(pos):02d}" if str(pos).isdigit() else str(pos)
                        with st.container(border=True):
                            st.markdown(
                                f'<div class="item-title">'
                                f'<span class="row-num">{esc(pos_str)}</span>'
                                f'{esc(module.get("title", ""))}'
                                f'</div>'
                                f'<div class="item-desc" style="-webkit-line-clamp:unset;margin-bottom:8px;">'
                                f'{esc(module.get("description") or "Aucune description disponible.")}'
                                f'</div>',
                                unsafe_allow_html=True,
                            )
                            if st.button(
                                "Voir les leçons →",
                                key=f"open_module_{module['id']}",
                            ):
                                st.session_state.selected_module = module["id"]
                                st.session_state.selected_module_title = module["title"]
                                back_to_lessons()
                                st.rerun()
            except requests.RequestException as exc:
                st.error(f"Erreur lors du chargement des modules : {exc}")

        elif not st.session_state.selected_lesson:
            course_id = st.session_state.selected_course
            module_id = st.session_state.selected_module
            course_title = st.session_state.selected_course_title or "Formation"
            module_title = st.session_state.selected_module_title or "Module"
            if st.button("← Modules", key="back_modules"):
                back_to_modules()
                st.rerun()
            render_breadcrumb(["Mes formations", course_title, module_title])
            render_header(module_title, "Choisissez une leçon pour commencer.")

            try:
                response = api_get(
                    f"/organizations/{organization_id}/courses/{course_id}"
                    f"/modules/{module_id}/lessons/"
                )
                if response.status_code != 200:
                    show_api_error(response, "Chargement des leçons impossible")
                else:
                    lessons = sorted(response.json(), key=lambda x: x.get("position", 0))
                    if not lessons:
                        st.info("Ce module ne contient aucune leçon.")
                    for lesson in lessons:
                        pos = lesson.get("position", "")
                        pos_str = f"{int(pos):02d}" if str(pos).isdigit() else str(pos)
                        has_content = bool((lesson.get("content") or "").strip())
                        tag_html = (
                            '<span class="tag tag-ok">Disponible</span>'
                            if has_content
                            else '<span class="tag tag-warn">Vide</span>'
                        )
                        with st.container(border=True):
                            st.markdown(
                                f'<div class="row-head">'
                                f'<div class="item-title" style="margin:0;">'
                                f'<span class="row-num">{esc(pos_str)}</span>'
                                f'{esc(lesson.get("title", ""))}'
                                f'</div>'
                                f'{tag_html}'
                                f'</div>',
                                unsafe_allow_html=True,
                            )
                            if st.button(
                                "Ouvrir la leçon →",
                                key=f"open_lesson_{lesson['id']}",
                            ):
                                st.session_state.selected_lesson = lesson["id"]
                                st.session_state.selected_lesson_title = lesson["title"]
                                st.rerun()
            except requests.RequestException as exc:
                st.error(f"Erreur lors du chargement des leçons : {exc}")

        else:
            course_id = st.session_state.selected_course
            module_id = st.session_state.selected_module
            lesson_id = st.session_state.selected_lesson
            course_title = st.session_state.selected_course_title or "Formation"
            module_title = st.session_state.selected_module_title or "Module"
            lesson_title = st.session_state.selected_lesson_title or "Leçon"
            if st.button("← Leçons", key="back_lessons"):
                back_to_lessons()
                st.rerun()
            render_breadcrumb(["Mes formations", course_title, module_title, lesson_title])

            try:
                response = api_get(
                    f"/organizations/{organization_id}/courses/{course_id}"
                    f"/modules/{module_id}/lessons/{lesson_id}"
                )
                if response.status_code != 200:
                    show_api_error(response, "Chargement de la leçon impossible")
                else:
                    lesson = response.json()
                    content = lesson.get("content")
                    with st.container(border=True):
                        st.markdown(
                            f'<div class="lesson-head">'
                            f'<div class="lesson-kicker">Leçon {esc(lesson.get("position", ""))}</div>'
                            f'<h1 class="lesson-title">{esc(lesson.get("title", lesson_title))}</h1>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                        if content and content.strip():
                            render_lesson_visual_section(
                                lesson=lesson,
                                organization_id=organization_id,
                                course_id=course_id,
                                module_id=module_id,
                                lesson_id=lesson_id,
                                is_admin=is_admin,
                                api_post=api_post,
                                show_api_error=show_api_error,
                            )
                            st.divider()
                            st.markdown(content)
                        else:
                            st.info("Le contenu de cette leçon n'est pas encore disponible.")
                            if is_admin and st.button(
                                "Générer le contenu de cette leçon",
                                key=f"generate_lesson_{lesson_id}",
                                type="primary",
                            ):
                                try:
                                    with st.spinner("Génération du contenu en cours..."):
                                        gen_response = requests.post(
                                            f"{API_URL}/organizations/{organization_id}"
                                            f"/courses/{course_id}/modules/{module_id}"
                                            f"/lessons/{lesson_id}/generate",
                                            headers=auth_headers(),
                                            timeout=300,
                                        )
                                    if gen_response.status_code == 200:
                                        st.success("Contenu généré.")
                                        st.rerun()
                                    else:
                                        show_api_error(gen_response, "Génération impossible")
                                except requests.RequestException as exc:
                                    st.error(f"Erreur de connexion : {exc}")

            except requests.RequestException as exc:
                st.error(f"Erreur lors du chargement de la leçon : {exc}")

    # --------------------------------------------------------
    # GENERATE COURSE & DOCUMENTS RAG (DIRECTOR ONLY — ai_pages.py)
    # --------------------------------------------------------
    elif page == "Générer une formation":
        if not is_admin:
            st.error("Cette fonctionnalité est réservée au directeur de l'entreprise.")
            st.stop()
        render_generate_course_page(
            organization_id=organization_id,
            organization_name=organization_name,
            api_get=api_get,
            api_post=api_post,
            api_post_file=api_post_file,
            show_api_error=show_api_error,
            render_header=render_header,
            esc=esc,
            open_generated_course=open_generated_course,
        )

    elif page == "Documents (RAG)":
        if not is_admin:
            st.error("Cette fonctionnalité est réservée au directeur de l'entreprise.")
            st.stop()
        render_documents_rag_page(
            organization_id=organization_id,
            organization_name=organization_name,
            api_get=api_get,
            api_post=api_post,
            api_post_file=api_post_file,
            api_delete=api_delete,
            show_api_error=show_api_error,
            render_header=render_header,
            esc=esc,
            format_datetime=format_datetime,
            open_generate_from_doc=open_generate_from_doc,
        )

    # --------------------------------------------------------
    # QUIZZES
    # --------------------------------------------------------
    elif page == "Quiz":
        render_header(
            "Quiz et évaluations",
            "Répondez aux questions de chaque leçon et consultez les résultats.",
            meta=organization_name,
        )

        try:
            courses_response = api_get(f"/organizations/{organization_id}/courses/")
            if courses_response.status_code != 200:
                show_api_error(courses_response, "Chargement des formations impossible")
                st.stop()
            courses = [
                c for c in courses_response.json()
                if c.get("title") and c["title"].strip().lower() != "string"
            ]
        except requests.RequestException as exc:
            st.error(f"Erreur de connexion : {exc}")
            st.stop()

        if not courses:
            st.info("Aucune formation disponible.")
            st.stop()

        course_map = {c["id"]: c["title"] for c in courses}
        course_ids = list(course_map.keys())
        if st.session_state.quiz_selected_course not in course_ids:
            st.session_state.quiz_selected_course = course_ids[0]

        selected_course_id = st.selectbox(
            "Formation",
            options=course_ids,
            format_func=lambda cid: course_map[cid],
            key="quiz_selected_course",
        )

        if is_admin:
            with st.expander("Générer les quiz manquants pour cette formation"):
                st.caption("Crée un quiz de 5 questions pour chaque leçon qui n'en possède pas encore.")
                if st.button(
                    "Générer les quiz manquants",
                    type="primary",
                    key="generate_missing_quizzes",
                ):
                    try:
                        with st.spinner("Génération des quiz en cours..."):
                            gen_response = api_post(
                                f"/organizations/{organization_id}/courses/{selected_course_id}/quizzes/generate-missing",
                                params={"number_of_questions": 5},
                                timeout=900,
                            )
                        if gen_response.status_code == 200:
                            result = gen_response.json()
                            st.success("Traitement terminé.")
                            x, y, z = st.columns(3)
                            x.metric("Quiz créés", result.get("created_count", 0))
                            y.metric("Déjà existants", result.get("existing_count", 0))
                            z.metric("Échecs", result.get("failed_count", 0))
                            if result.get("failed"):
                                with st.expander("Détails des erreurs"):
                                    st.json(result["failed"])
                        else:
                            show_api_error(gen_response, "Génération des quiz impossible")
                    except requests.Timeout:
                        st.error("Délai dépassé. Consultez les logs du backend.")
                    except requests.RequestException as exc:
                        st.error(f"Erreur de connexion : {exc}")

        try:
            modules_response = api_get(
                f"/organizations/{organization_id}/courses/{selected_course_id}/modules/"
            )
            if modules_response.status_code != 200:
                show_api_error(modules_response, "Chargement des modules impossible")
                st.stop()
            modules = sorted(modules_response.json(), key=lambda m: m.get("position", 0))
        except requests.RequestException as exc:
            st.error(f"Erreur de connexion : {exc}")
            st.stop()

        if not modules:
            st.info("Cette formation ne contient aucun module.")
            st.stop()

        total_lessons = 0
        total_quizzes = 0

        for module in modules:
            module_id = module["id"]
            pos = module.get("position", "")
            pos_str = f"{int(pos):02d}" if str(pos).isdigit() else str(pos)
            st.markdown(
                f'<div class="mod-head">'
                f'<span class="row-num">{esc(pos_str)}</span>'
                f'{esc(module.get("title", ""))}'
                f'</div>',
                unsafe_allow_html=True,
            )

            try:
                lessons_response = api_get(
                    f"/organizations/{organization_id}/courses/{selected_course_id}"
                    f"/modules/{module_id}/lessons/"
                )
                if lessons_response.status_code != 200:
                    show_api_error(lessons_response, "Chargement des leçons impossible")
                    continue
                lessons = sorted(lessons_response.json(), key=lambda l: l.get("position", 0))
            except requests.RequestException as exc:
                st.error(f"Erreur de connexion : {exc}")
                continue

            for lesson in lessons:
                total_lessons += 1
                lesson_id = lesson["id"]
                lesson_title = lesson.get("title", "Leçon")
                quiz_endpoint = (
                    f"/organizations/{organization_id}/courses/{selected_course_id}"
                    f"/modules/{module_id}/lessons/{lesson_id}/quizzes/"
                )
                try:
                    quiz_response = api_get(quiz_endpoint)
                    if quiz_response.status_code != 200:
                        show_api_error(quiz_response, f"Quiz indisponibles pour {lesson_title}")
                        continue
                    quizzes = quiz_response.json()
                except requests.RequestException as exc:
                    st.error(f"Erreur de connexion : {exc}")
                    continue

                badge_text = f"{len(quizzes)} quiz" if quizzes else "aucun quiz"
                with st.expander(f"{lesson_title}  ·  {badge_text}", expanded=False):
                    if not quizzes:
                        st.info("Aucun quiz pour cette leçon.")
                    for quiz in quizzes:
                        total_quizzes += 1
                        quiz_id = quiz["id"]
                        passing_score = quiz.get("passing_score", 70)
                        st.markdown(
                            f'<div class="row-head">'
                            f'<span style="font-weight:600;color:#191918;">{esc(quiz.get("title", "Quiz"))}</span>'
                            f'<span class="tag tag-accent">Seuil : {esc(passing_score)}%</span>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                        if quiz.get("description"):
                            st.caption(quiz["description"])

                        questions = sorted(
                            quiz.get("questions", []),
                            key=lambda q: q.get("position", 0),
                        )
                        if not questions:
                            st.warning("Ce quiz ne contient aucune question.")
                            continue

                        submitted_answers = []
                        with st.form(f"quiz_form_{quiz_id}"):
                            for q_index, question in enumerate(questions, start=1):
                                question_id = question["id"]
                                answers = question.get("answers", [])
                                st.markdown(f"**{q_index}. {question.get('content', '')}**")
                                if not answers:
                                    st.warning("Aucune proposition disponible.")
                                    continue

                                answer_lookup = {
                                    answer["id"]: answer.get("content", "")
                                    for answer in answers
                                }
                                q_type = str(question.get("question_type", "qcm")).lower().strip()
                                multiple_types = {
                                    "multiple_choice", "multiple", "multi_select",
                                    "checkbox", "qcm_multiple",
                                }

                                if q_type in multiple_types:
                                    selected_ids = []
                                    st.caption("Plusieurs réponses possibles.")
                                    for answer_id, answer_text in answer_lookup.items():
                                        checked = st.checkbox(
                                            answer_text,
                                            key=f"q_{quiz_id}_{question_id}_{answer_id}",
                                        )
                                        if checked:
                                            selected_ids.append(answer_id)
                                else:
                                    selected_id = st.radio(
                                        "Choisissez une réponse",
                                        options=list(answer_lookup.keys()),
                                        format_func=lambda aid, lookup=answer_lookup: lookup[aid],
                                        index=None,
                                        key=f"q_{quiz_id}_{question_id}",
                                    )
                                    selected_ids = [selected_id] if selected_id else []

                                submitted_answers.append({
                                    "question_id": question_id,
                                    "selected_answer_ids": selected_ids,
                                })
                                if q_index < len(questions):
                                    st.divider()

                            submit_clicked = st.form_submit_button(
                                "Soumettre mes réponses",
                                type="primary",
                            )

                        if submit_clicked:
                            if not submitted_answers:
                                st.error("Aucune question à soumettre.")
                            else:
                                try:
                                    with st.spinner("Correction en cours..."):
                                        submit_response = api_post(
                                            f"/organizations/{organization_id}/courses/{selected_course_id}"
                                            f"/modules/{module_id}/lessons/{lesson_id}"
                                            f"/quizzes/{quiz_id}/submit",
                                            payload={"answers": submitted_answers},
                                            timeout=90,
                                        )
                                    if submit_response.status_code in (200, 201):
                                        st.session_state.quiz_results[quiz_id] = submit_response.json()
                                        st.success("Réponses corrigées.")
                                    else:
                                        show_api_error(submit_response, "Soumission impossible")
                                except requests.RequestException as exc:
                                    st.error(f"Impossible de soumettre le quiz : {exc}")

                        previous_result = st.session_state.quiz_results.get(quiz_id)
                        if previous_result:
                            display_quiz_result(previous_result)

                        history_label = (
                            "Historique des tentatives des employés"
                            if is_admin
                            else "Mon historique"
                        )
                        with st.expander(history_label, expanded=False):
                            attempts_endpoint = (
                                f"/organizations/{organization_id}/courses/{selected_course_id}"
                                f"/modules/{module_id}/lessons/{lesson_id}"
                                f"/quizzes/{quiz_id}/attempts"
                            )
                            try:
                                attempts_response = api_get(attempts_endpoint)
                                if attempts_response.status_code != 200:
                                    show_api_error(attempts_response, "Historique indisponible")
                                else:
                                    attempts = attempts_response.json()
                                    if not attempts:
                                        st.info("Aucune tentative enregistrée.")
                                    elif is_admin:
                                        rows = []
                                        for attempt in attempts:
                                            rows.append({
                                                "Employé": (
                                                    f"{attempt.get('employee_first_name', '')} "
                                                    f"{attempt.get('employee_last_name', '')}"
                                                ).strip(),
                                                "E-mail": attempt.get("employee_email", ""),
                                                "Formation": attempt.get("course_title", course_map[selected_course_id]),
                                                "Quiz": attempt.get("quiz_title", quiz.get("title", "")),
                                                "Score": f"{attempt.get('score', 0)}/100",
                                                "Points": (
                                                    f"{attempt.get('earned_points', 0)}/"
                                                    f"{attempt.get('total_points', 0)}"
                                                ),
                                                "Résultat": "Réussi" if attempt.get("passed") else "Non réussi",
                                                "Date": format_datetime(attempt.get("completed_at")),
                                            })
                                        st.dataframe(rows, use_container_width=True, hide_index=True)
                                    else:
                                        for attempt_index, attempt in enumerate(attempts, start=1):
                                            with st.container(border=True):
                                                st.markdown(f"**Tentative {attempt_index}**")
                                                x, y, z = st.columns(3)
                                                x.metric("Score", f"{attempt.get('score', 0)}/100")
                                                y.metric(
                                                    "Points",
                                                    f"{attempt.get('earned_points', 0)}/"
                                                    f"{attempt.get('total_points', 0)}",
                                                )
                                                z.metric(
                                                    "Résultat",
                                                    "Réussi" if attempt.get("passed") else "Non réussi",
                                                )
                                                if attempt.get("completed_at"):
                                                    st.caption(f"Date : {format_datetime(attempt['completed_at'])}")
                            except requests.RequestException as exc:
                                st.error(f"Impossible de récupérer l'historique : {exc}")

        st.divider()
        x, y = st.columns(2)
        with x:
            render_stat("Leçons examinées", total_lessons)
        with y:
            render_stat("Quiz disponibles", total_quizzes)

    # --------------------------------------------------------
    # SETTINGS
    # --------------------------------------------------------
    elif page == "Paramètres":
        render_header(
            "Paramètres",
            "Informations de votre compte et de votre organisation.",
        )

        col_profile, col_org = st.columns(2, gap="large")
        with col_profile:
            with st.container(border=True):
                st.markdown("#### Profil")
                st.markdown(
                    f'<div class="kv"><span class="kv-k">Prénom</span>'
                    f'<span class="kv-v">{esc(first_name or "—")}</span></div>'
                    f'<div class="kv"><span class="kv-k">Nom</span>'
                    f'<span class="kv-v">{esc(last_name or "—")}</span></div>'
                    f'<div class="kv"><span class="kv-k">E-mail</span>'
                    f'<span class="kv-v">{esc(user.get("email", "—"))}</span></div>'
                    f'<div class="kv"><span class="kv-k">Statut</span>'
                    f'<span class="tag tag-ok">Actif</span></div>',
                    unsafe_allow_html=True,
                )

        with col_org:
            with st.container(border=True):
                st.markdown("#### Organisation active")
                st.markdown(
                    f'<div class="kv"><span class="kv-k">Entreprise</span>'
                    f'<span class="kv-v">{esc(organization_name)}</span></div>'
                    f'<div class="kv"><span class="kv-k">Profil</span>'
                    f'<span class="kv-v">{esc(role_label)}</span></div>'
                    f'<div class="kv"><span class="kv-k">Identifiant rôle</span>'
                    f'<span class="tag">{esc(role)}</span></div>'
                    f'<div class="kv"><span class="kv-k">Organisations</span>'
                    f'<span class="kv-v">{len(organization_options)}</span></div>',
                    unsafe_allow_html=True,
                )
