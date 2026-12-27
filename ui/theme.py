"""Centralized SaaS design tokens, CSS styling, and shared UI primitives."""

import html

import streamlit as st


BRAND_LOGO_SVG = """
<svg width="32" height="32" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <defs>
    <linearGradient id="dr_bg" x1="0" y1="0" x2="32" y2="32" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0F172A"/>
      <stop offset="100%" stop-color="#1E1B4B"/>
    </linearGradient>
    <linearGradient id="dr_edge" x1="10" y1="11" x2="22" y2="21" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#A5B4FC"/>
      <stop offset="100%" stop-color="#6366F1"/>
    </linearGradient>
  </defs>
  <rect width="32" height="32" rx="8" fill="url(#dr_bg)"/>
  <rect x="0.5" y="0.5" width="31" height="31" rx="7.5" stroke="#312E81" stroke-opacity="0.7"/>
  <path d="M11 11.5H21M11 11.5L16 20.5M21 11.5L16 20.5" stroke="url(#dr_edge)" stroke-width="1.6" stroke-linecap="round"/>
  <circle cx="11" cy="11.5" r="2.5" fill="#818CF8"/>
  <circle cx="21" cy="11.5" r="2.5" fill="#E0E7FF"/>
  <circle cx="16" cy="20.5" r="2.7" fill="#6366F1"/>
</svg>
""".strip()


def apply_theme() -> None:
    """Inject a clean, responsive, high-contrast SaaS stylesheet via st.html."""
    st.html(
        """
        <style>
        /* Layout & horizontal overflow guard */
        div[data-testid="stMainBlockContainer"],
        .main .block-container {
            max-width: 1120px;
            padding-top: 2rem;
            padding-bottom: 3.5rem;
            padding-left: 2.25rem;
            padding-right: 2.25rem;
        }
        section.main {
            overflow-x: hidden;
        }

        /* Sidebar surface & spacing */
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E2E8F0;
        }
        section[data-testid="stSidebar"] div[data-testid="stSidebarContent"] {
            padding-top: 1.1rem;
        }

        /* Brand lockup */
        .brand-row {
            display: flex;
            align-items: center;
            gap: 11px;
            padding: 6px 4px 14px 4px;
            margin-bottom: 12px;
            border-bottom: 1px solid #E2E8F0;
        }
        .brand-name {
            font-size: 1rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.15;
            letter-spacing: -0.02em;
        }
        .brand-sub {
            font-size: 0.72rem;
            font-weight: 500;
            color: #64748B;
            line-height: 1.2;
            margin-top: 2px;
        }
        .nav-section-label {
            font-size: 0.68rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #64748B;
            margin: 14px 0 6px 2px;
        }

        /* Sidebar navigation buttons */
        section[data-testid="stSidebar"] div.stButton > button {
            justify-content: flex-start;
            text-align: left;
            border-radius: 9px;
            padding: 0.52rem 0.78rem;
            font-size: 0.88rem;
            font-weight: 500;
            border: 1px solid transparent;
            transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
        }
        section[data-testid="stSidebar"] div.stButton > button[kind="secondary"] {
            background-color: transparent;
            color: #334155;
        }
        section[data-testid="stSidebar"] div.stButton > button[kind="secondary"]:hover {
            background-color: #F1F5F9;
            color: #0F172A;
        }
        section[data-testid="stSidebar"] div.stButton > button[kind="primary"] {
            background-color: #EEF2FF;
            color: #3730A3;
            border: 1px solid #C7D2FE;
            font-weight: 600;
            box-shadow: 0 1px 2px rgba(79, 70, 229, 0.08);
        }
        section[data-testid="stSidebar"] div.stButton > button[kind="primary"]:hover {
            background-color: #E0E7FF;
            color: #312E81;
        }

        /* Sidebar info cards */
        .sb-card {
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 11px;
            padding: 11px 12px;
            margin-top: 6px;
            margin-bottom: 10px;
        }
        .sb-card-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 8px;
        }
        .sb-card-title {
            font-size: 0.68rem;
            font-weight: 600;
            color: #64748B;
            text-transform: uppercase;
            letter-spacing: 0.07em;
        }
        .sb-model-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            padding: 4px 0;
            border-bottom: 1px solid #E2E8F0;
            font-size: 0.77rem;
        }
        .sb-model-row:last-child {
            border-bottom: none;
            padding-bottom: 0;
        }
        .sb-model-role {
            color: #475569;
            font-weight: 500;
        }
        .sb-model-tag {
            font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
            font-size: 0.71rem;
            color: #1E293B;
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 6px;
            padding: 1px 6px;
        }
        .sb-health-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 6px 0;
            border-bottom: 1px solid #E2E8F0;
        }
        .sb-health-row:last-child {
            border-bottom: none;
            padding-bottom: 0;
        }
        .sb-health-left {
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .sb-health-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
            flex-shrink: 0;
        }
        .sb-health-name {
            font-size: 0.8rem;
            font-weight: 500;
            color: #0F172A;
        }
        .sb-health-msg {
            font-size: 0.73rem;
            color: #475569;
        }
        .sb-health-lat {
            font-size: 0.68rem;
            color: #94A3B8;
            margin-left: 5px;
            font-family: 'JetBrains Mono', ui-monospace, monospace;
        }

        /* Unified Page Header across Research, Knowledge Base, Analytics */
        .page-header {
            padding-bottom: 1rem;
            margin-bottom: 1.35rem;
            border-bottom: 1px solid #E2E8F0;
        }
        .page-eyebrow {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-size: 0.68rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #4F46E5;
            background-color: #EEF2FF;
            border: 1px solid #C7D2FE;
            padding: 2px 9px;
            border-radius: 999px;
            margin-bottom: 8px;
        }
        .page-title {
            font-size: 1.75rem;
            font-weight: 700;
            color: #0F172A;
            letter-spacing: -0.025em;
            line-height: 1.2;
            margin: 0 0 5px 0;
        }
        .page-subtitle {
            font-size: 0.93rem;
            color: #475569;
            margin: 0;
            line-height: 1.5;
        }

        /* Elevated Cards, Forms, and Metrics */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stForm"] {
            background-color: #FFFFFF;
            border-color: #E2E8F0 !important;
            border-radius: 13px !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        div[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"],
        div.stButton > button[kind="primary"] {
            background-color: #4F46E5;
            color: #FFFFFF;
            border: 1px solid #4338CA;
            border-radius: 8px;
            font-weight: 600;
            box-shadow: 0 1px 2px rgba(79, 70, 229, 0.18);
        }
        div[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"]:hover,
        div.stButton > button[kind="primary"]:hover {
            background-color: #4338CA;
            border-color: #3730A3;
        }

        div[data-testid="stMetric"] {
            background-color: #FFFFFF;
            border-radius: 11px;
            padding: 12px 14px;
        }
        div[data-testid="stMetric"] label {
            color: #64748B !important;
            font-size: 0.74rem !important;
            font-weight: 600 !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
            color: #0F172A !important;
            font-weight: 700 !important;
            font-variant-numeric: tabular-nums;
        }

        /* Result Header & Status Pills */
        .result-header-card {
            background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
            border: 1px solid #E2E8F0;
            border-radius: 13px;
            padding: 18px 22px;
            margin-bottom: 14px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        .result-query-label {
            font-size: 0.7rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: #64748B;
            margin-bottom: 6px;
        }
        .result-query-text {
            font-size: 1.15rem;
            font-weight: 600;
            color: #0F172A;
            line-height: 1.45;
            margin-bottom: 13px;
            word-break: break-word;
        }
        .meta-pill-row {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            align-items: center;
        }
        .meta-pill {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 500;
            background-color: #F1F5F9;
            color: #334155;
            border: 1px solid #E2E8F0;
        }
        .meta-pill.success {
            background-color: #ECFDF5;
            color: #065F46;
            border-color: #A7F3D0;
            font-weight: 600;
        }
        .meta-pill.error {
            background-color: #FEF2F2;
            color: #991B1B;
            border-color: #FECACA;
            font-weight: 600;
        }
        .meta-pill.accent {
            background-color: #EEF2FF;
            color: #3730A3;
            border-color: #C7D2FE;
            font-weight: 600;
        }

        /* Empty-State Workflow Pillars */
        .workflow-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px;
            margin-top: 12px;
            margin-bottom: 8px;
        }
        .workflow-card {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 14px 16px;
        }
        .workflow-step {
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #4F46E5;
            margin-bottom: 4px;
        }
        .workflow-title {
            font-size: 0.92rem;
            font-weight: 600;
            color: #0F172A;
            margin-bottom: 4px;
        }
        .workflow-desc {
            font-size: 0.8rem;
            color: #475569;
            line-height: 1.45;
            margin: 0;
        }

        /* Tabs polish */
        button[data-baseweb="tab"] {
            font-size: 0.88rem !important;
            font-weight: 600 !important;
            color: #475569 !important;
            padding-left: 4px !important;
            padding-right: 12px !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #4F46E5 !important;
        }

        /* Markdown Tables (Analytics Route Usage & Recent Requests) */
        div[data-testid="stMarkdownContainer"] table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.84rem;
            font-variant-numeric: tabular-nums;
            margin-top: 0.25rem;
            margin-bottom: 0.25rem;
        }
        div[data-testid="stMarkdownContainer"] table thead th {
            background-color: #F8FAFC;
            color: #475569;
            font-size: 0.72rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            text-align: left;
            padding: 9px 12px;
            border-bottom: 1px solid #E2E8F0;
        }
        div[data-testid="stMarkdownContainer"] table tbody td {
            padding: 8px 12px;
            border-bottom: 1px solid #F1F5F9;
            color: #1E293B;
        }
        div[data-testid="stMarkdownContainer"] table tbody tr:hover {
            background-color: #F8FAFC;
        }

        /* Answer prose readability */
        div[data-testid="stMarkdownContainer"] p,
        div[data-testid="stMarkdownContainer"] li {
            line-height: 1.65;
        }

        /* Mobile / Narrow Viewport Adjustments */
        @media (max-width: 768px) {
            div[data-testid="stMainBlockContainer"],
            .main .block-container {
                padding-top: 1.25rem;
                padding-left: 1rem;
                padding-right: 1rem;
            }
            .page-title {
                font-size: 1.4rem;
            }
            .workflow-grid {
                grid-template-columns: 1fr;
            }
        }
        </style>
        """
    )


def render_page_header(title: str, subtitle: str, *, eyebrow: str | None = None) -> None:
    """Render a consistent, restrained SaaS page header across all views."""
    eyebrow_html = f'<div class="page-eyebrow">{html.escape(eyebrow)}</div>' if eyebrow else ""
    st.html(
        f"""
        <div class="page-header">
            {eyebrow_html}
            <h1 class="page-title">{html.escape(title)}</h1>
            <p class="page-subtitle">{html.escape(subtitle)}</p>
        </div>
        """
    )


def render_pipeline_overview() -> None:
    """Render a clean 3-pillar empty-state overview of the research pipeline."""
    st.html(
        """
        <div class="workflow-grid">
            <div class="workflow-card">
                <div class="workflow-step">01 · Intelligent Routing</div>
                <div class="workflow-title">Adaptive Model Selection</div>
                <p class="workflow-desc">Scores query complexity and checks semantic cache before dispatching Fast or Quality synthesis.</p>
            </div>
            <div class="workflow-card">
                <div class="workflow-step">02 · Hybrid Evidence</div>
                <div class="workflow-title">Web Search + Local RAG</div>
                <p class="workflow-desc">Combines live DuckDuckGo web results with vector-retrieved chunks from your ChromaDB corpus.</p>
            </div>
            <div class="workflow-card">
                <div class="workflow-step">03 · Multi-Agent Crew</div>
                <div class="workflow-title">Verified Synthesis</div>
                <p class="workflow-desc">Web Searcher, Research Analyst, and Technical Writer collaborate with full stage observability.</p>
            </div>
        </div>
        """
    )
