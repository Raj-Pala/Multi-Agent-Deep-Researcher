"""Collapsible SaaS sidebar with brand identity, navigation, and system status."""

import html

import streamlit as st

from routing.models import FAST_SYNTHESIS_MODEL, QUALITY_SYNTHESIS_MODEL, SEARCH_MODEL
from semantic_cache.models import EMBEDDING_MODEL
from ui.health import SystemHealth, render_health_sidebar, run_health_checks
from ui.theme import BRAND_LOGO_SVG


NAV_ITEMS: tuple[tuple[str, str, str], ...] = (
    ("Research", "nav_research", ":material/manage_search:"),
    ("Knowledge Base", "nav_kb", ":material/library_books:"),
    ("Analytics", "nav_analytics", ":material/analytics:"),
)


def _short_model(model_name: str) -> str:
    return html.escape(model_name.removeprefix("ollama/"))


def render_sidebar(health: SystemHealth) -> str:
    """Render the collapsible sidebar and return the active page name."""
    st.session_state.setdefault("console_view", "Research")
    active = st.session_state.console_view
    if active not in {item[0] for item in NAV_ITEMS}:
        active = "Research"
        st.session_state.console_view = active

    with st.sidebar:
        st.html(
            f"""
            <div class="brand-row">
                {BRAND_LOGO_SVG}
                <div>
                    <div class="brand-name">DeepResearch</div>
                    <div class="brand-sub">Multi-Agent Platform</div>
                </div>
            </div>
            <div class="nav-section-label">Workspace</div>
            """
        )

        for label_text, key, icon in NAV_ITEMS:
            is_active = active == label_text
            if st.button(
                label_text,
                key=key,
                icon=icon,
                type="primary" if is_active else "secondary",
                width="stretch",
            ):
                if active != label_text:
                    st.session_state.console_view = label_text
                    st.rerun()

        st.html(
            f"""
            <div class="nav-section-label">Pipeline Models</div>
            <div class="sb-card">
                <div class="sb-model-row">
                    <span class="sb-model-role">Search</span>
                    <span class="sb-model-tag">{_short_model(SEARCH_MODEL)}</span>
                </div>
                <div class="sb-model-row">
                    <span class="sb-model-role">Fast</span>
                    <span class="sb-model-tag">{_short_model(FAST_SYNTHESIS_MODEL)}</span>
                </div>
                <div class="sb-model-row">
                    <span class="sb-model-role">Quality</span>
                    <span class="sb-model-tag">{_short_model(QUALITY_SYNTHESIS_MODEL)}</span>
                </div>
                <div class="sb-model-row">
                    <span class="sb-model-role">Embed</span>
                    <span class="sb-model-tag">{_short_model(EMBEDDING_MODEL)}</span>
                </div>
            </div>
            """
        )

        render_health_sidebar(health)
        if st.button(
            "Refresh Status",
            key="refresh_health",
            icon=":material/refresh:",
            width="stretch",
        ):
            st.session_state.system_health = run_health_checks()
            st.rerun()

    return st.session_state.console_view
