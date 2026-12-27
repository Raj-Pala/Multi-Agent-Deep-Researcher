"""Streamlit frontend for the Multi-Agent Deep Researcher platform."""

import datetime
import logging

import streamlit as st

from agents import run_research_detailed
from ui.analytics import render_analytics
from ui.formatting import duration, label
from ui.health import run_health_checks
from ui.knowledge_base import render_knowledge_base_page
from ui.progress import ResearchProgress
from ui.research_console import render_research_console
from ui.sidebar import render_sidebar
from ui.theme import apply_theme, render_page_header, render_pipeline_overview


logger = logging.getLogger(__name__)

STARTER_PROMPTS: tuple[tuple[str, str, str], ...] = (
    (
        "Model Context Protocol",
        "What is the Model Context Protocol (MCP) and how does it standardize tool integration for AI agents?",
        ":material/hub:",
    ),
    (
        "RAG vs. Fine-Tuning",
        "Compare Retrieval-Augmented Generation (RAG) with model fine-tuning: trade-offs, latency, cost, and deployment criteria.",
        ":material/compare_arrows:",
    ),
    (
        "Zero Trust Security",
        "Explain Zero Trust security architecture principles and compare them with traditional perimeter-based security.",
        ":material/shield:",
    ),
    (
        "Edge vs. Cloud IoT",
        "Compare edge computing and cloud computing for real-time IoT workloads in terms of latency, bandwidth, and privacy.",
        ":material/memory:",
    ),
)


def _sync_state(widget_key: str, backing_key: str) -> None:
    """Persist widget state across sidebar view switches."""
    st.session_state[backing_key] = st.session_state[widget_key]


def _render_session_history() -> None:
    """Render compact session history for revisiting prior answers without re-running."""
    history = st.session_state.get("research_history", [])
    if not history:
        return
    with st.expander(
        f"Recent Session History ({len(history)})",
        icon=":material/history:",
        expanded=False,
    ):
        for idx, item in enumerate(history):
            route_lbl = label(item.routing.selected_route if item.routing else None)
            runtime_lbl = duration(item.timings.total_ms, missing="—")
            status_badge = ":green-badge[Completed]" if item.status == "SUCCESS" else ":red-badge[Failed]"
            with st.container(border=True):
                cols = st.columns([4.2, 1], vertical_alignment="center")
                with cols[0]:
                    preview = f"{item.query[:110]}{'...' if len(item.query) > 110 else ''}"
                    st.markdown(f"{status_badge} **{preview}**")
                    st.caption(
                        f"Status: {item.status} · Route: {route_lbl} · "
                        f"Cache: {label(item.cache.status)} · Runtime: {runtime_lbl}"
                    )
                with cols[1]:
                    if st.button("Open", key=f"load_history_{idx}", icon=":material/open_in_new:", width="stretch"):
                        st.session_state.research_execution = item
                        st.session_state.research_result = (
                            item.final_answer if item.status == "SUCCESS" else None
                        )
                        st.session_state.research_error = None
                        st.rerun()


def _render_research_workspace() -> None:
    """Render the primary Research Workspace and answer console."""
    render_page_header(
        "Research Workspace",
        "Ask a research question to orchestrate web search, local document retrieval, and multi-agent synthesis.",
        eyebrow="Research Workspace",
    )

    if st.session_state.pop("_apply_prompt_prefill", False):
        st.session_state["research_query"] = st.session_state["_cfg_research_query"]
    else:
        st.session_state.setdefault("research_query", st.session_state["_cfg_research_query"])
    st.session_state.setdefault("model_route", st.session_state["_cfg_model_route"])
    st.session_state.setdefault("use_rag", st.session_state["_cfg_use_rag"])
    st.session_state.setdefault("use_cache", st.session_state["_cfg_use_cache"])

    with st.container(border=True):
        ctrl_route, ctrl_rag, ctrl_cache = st.columns(
            [1.4, 1.3, 1.3],
            gap="medium",
            vertical_alignment="bottom",
        )
        with ctrl_route:
            model_route = st.selectbox(
                "Model route",
                ["Auto", "Fast", "Quality"],
                key="model_route",
                help="Auto selects Fast or Quality by query complexity.",
            )
        with ctrl_rag:
            use_rag = st.checkbox(
                "Use local knowledge base",
                key="use_rag",
            )
        with ctrl_cache:
            use_cache = st.toggle(
                "Use semantic cache",
                key="use_cache",
            )

    with st.form("research_form", border=True):
        query = st.text_area(
            "Research query",
            placeholder="Ask anything — e.g., Compare RAG and fine-tuning for enterprise knowledge assistants...",
            height=130,
            key="research_query",
            label_visibility="collapsed",
        )
        foot_info, foot_btn = st.columns([3.2, 1.1], gap="medium", vertical_alignment="center")
        with foot_info:
            st.caption(
                f"Active configuration: {model_route} route · "
                f"Knowledge Base {'On' if use_rag else 'Off'} · "
                f"Semantic Cache {'On' if use_cache else 'Off'}"
            )
        with foot_btn:
            submitted = st.form_submit_button(
                "Start Research",
                type="primary",
                icon=":material/play_arrow:",
                width="stretch",
            )

    # Keep backing settings synced on every run so sidebar page switching preserves choices.
    st.session_state["_cfg_research_query"] = query
    st.session_state["_cfg_model_route"] = model_route
    st.session_state["_cfg_use_rag"] = use_rag
    st.session_state["_cfg_use_cache"] = use_cache

    if st.session_state.research_execution is None and not submitted:
        with st.container(border=True):
            st.caption("Try a starter prompt:")
            chip_cols = st.columns(len(STARTER_PROMPTS), gap="small")
            for idx, (short_title, prompt_text, prompt_icon) in enumerate(STARTER_PROMPTS):
                with chip_cols[idx]:
                    if st.button(
                        short_title,
                        key=f"starter_prompt_{idx}",
                        icon=prompt_icon,
                        width="stretch",
                    ):
                        st.session_state["_cfg_research_query"] = prompt_text
                        st.session_state["_apply_prompt_prefill"] = True
                        st.rerun()

    if submitted:
        clean_query = query.strip()
        if not clean_query:
            st.warning("Please enter a research question before starting.")
        else:
            st.session_state.research_result = None
            st.session_state.research_execution = None
            st.session_state.research_error = None
            progress = ResearchProgress()
            try:
                execution = progress.run(
                    run_research_detailed,
                    clean_query,
                    use_rag=use_rag,
                    use_cache=use_cache,
                    model_route=model_route.lower(),
                )
                progress.finish(execution.status == "SUCCESS")
                st.session_state.research_execution = execution
                if execution.status == "SUCCESS":
                    st.session_state.research_result = execution.final_answer
                history = st.session_state.research_history
                history.insert(0, execution)
                st.session_state.research_history = history[:10]
            except Exception as exc:
                logger.warning("Research execution failed (%s): %s", type(exc).__name__, exc)
                progress.finish(False)
                st.session_state.research_error = (
                    "Research could not be completed. Check that Ollama is running "
                    "and your internet connection is available, then try again."
                )

    if st.session_state.research_error:
        st.error(st.session_state.research_error)

    if st.session_state.research_execution is not None:
        current_exec = st.session_state.research_execution
        if st.session_state.research_result:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            report_content = (
                f"# Research Report\n\n"
                f"*Generated on {timestamp} via Multi-Agent Deep Researcher*\n\n"
                f"---\n\n"
                f"**Query:** {current_exec.query}\n\n"
                f"---\n\n"
                f"{st.session_state.research_result}"
            )
            action_spacer, export_col = st.columns([3.2, 1.1], vertical_alignment="center")
            with action_spacer:
                st.caption("Research synthesis and execution trace ready.")
            with export_col:
                st.download_button(
                    label="Export Research Report (.md)",
                    data=report_content,
                    file_name=f"Research_Report_{timestamp}.md",
                    mime="text/markdown",
                    icon=":material/download:",
                    width="stretch",
                )
        render_research_console(current_exec)
    elif not submitted:
        render_pipeline_overview()
        st.caption(
            "Your research synthesis, verified web sources, local RAG citations, and agent deliverables will appear here."
        )

    _render_session_history()


def main() -> None:
    st.set_page_config(
        page_title="DeepResearch · Multi-Agent Researcher",
        page_icon=":material/manage_search:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    apply_theme()

    if "system_health" not in st.session_state:
        st.session_state.system_health = run_health_checks()
    health = st.session_state.system_health

    st.session_state.setdefault("_cfg_research_query", "")
    st.session_state.setdefault("_cfg_model_route", "Auto")
    st.session_state.setdefault("_cfg_use_rag", True)
    st.session_state.setdefault("_cfg_use_cache", True)
    st.session_state.setdefault("research_result", None)
    st.session_state.setdefault("research_execution", None)
    st.session_state.setdefault("research_error", None)
    st.session_state.setdefault("research_history", [])

    active_view = render_sidebar(health)

    if active_view == "Knowledge Base":
        render_knowledge_base_page()
    elif active_view == "Analytics":
        render_analytics()
    else:
        _render_research_workspace()


if __name__ == "__main__":
    main()
