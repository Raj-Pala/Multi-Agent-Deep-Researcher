"""Answer-first research results console with structured tabs and safe rendering."""

import html
from urllib.parse import urlsplit

import streamlit as st

from observability.models import ResearchExecutionResult
from ui.formatting import duration, label, optional, reason, tokens


def _render_result_header(result: ResearchExecutionResult) -> None:
    """Render the query title and high-contrast status metadata pills."""
    route = result.routing
    is_error = result.status == "ERROR"
    status_class = "error" if is_error else "success"
    status_text = "Failed" if is_error else "Completed"
    dot_color = "#DC2626" if is_error else "#059669"

    route_text = label(route.selected_route if route else None)
    complexity_text = route.complexity if route else "Not available"
    cache_text = label(result.cache.status)
    runtime_text = duration(result.timings.total_ms, missing="Not available")
    tokens_text = tokens(result.usage.total_tokens)

    st.html(
        f"""
        <div class="result-header-card">
            <div class="result-query-label">Research Query</div>
            <div class="result-query-text">{html.escape(result.query)}</div>
            <div class="meta-pill-row">
                <span class="meta-pill {status_class}">
                    <span style="width:7px;height:7px;border-radius:50%;background:{dot_color};display:inline-block;"></span>
                    {status_text}
                </span>
                <span class="meta-pill accent">Route: {html.escape(route_text)} ({html.escape(complexity_text)})</span>
                <span class="meta-pill">Cache: {html.escape(cache_text)}</span>
                <span class="meta-pill">Runtime: {html.escape(runtime_text)}</span>
                <span class="meta-pill">Tokens: {html.escape(tokens_text)}</span>
            </div>
        </div>
        """
    )


def _render_sources_and_evidence(result: ResearchExecutionResult) -> None:
    """Render web search results and local RAG evidence cleanly."""
    web_col, rag_col = st.columns(2, gap="medium")

    with web_col, st.container(border=True):
        st.subheader("Web Sources", icon=":material/travel_explore:")
        if not result.web.calls:
            st.caption("DDGS: Not executed")
        for index, call in enumerate(result.web.calls, 1):
            with st.container(border=True):
                st.markdown(f"**Search Call {index}**")
                st.text(f"Search query: {call.query}")
                st.caption(
                    f"Status: {call.status} · Duration: {duration(call.duration_ms)} · "
                    f"Returned results: {len(call.results)}"
                )
                if call.error_type:
                    st.text(f"Error type: {call.error_type}")
                if not call.results:
                    st.caption("No results returned.")
                for item in call.results:
                    st.text(item.title or "Untitled result")
                    # Limit links to real web schemes; never render raw HTML.
                    try:
                        url = urlsplit(item.url)
                        safe_url = url.scheme in ("http", "https") and bool(url.netloc)
                    except ValueError:
                        safe_url = False
                    if safe_url:
                        st.link_button(item.url, item.url, icon=":material/open_in_new:")
                    else:
                        st.text(f"URL: {item.url or 'Not available'}")
                    if item.snippet:
                        st.text(item.snippet)

    with rag_col, st.container(border=True):
        st.subheader("RAG Evidence", icon=":material/library_books:")
        st.markdown(
            f"Status: `{label(result.rag.status)}` · "
            f"Retrieved chunks: `{result.rag.chunk_count}` · "
            f"Retrieval time: `{duration(result.rag.duration_ms)}`"
        )
        if result.rag.reason:
            st.caption(f"Reason: {reason(result.rag.reason)}")
        if not result.rag.evidence:
            st.caption("No local evidence was used for this request.")
        for index, item in enumerate(result.rag.evidence, 1):
            with st.container(border=True):
                st.markdown(f"**Chunk {index} · Source: {item.source}**")
                if item.page is not None:
                    st.text(f"Page: {item.page}")
                dist_part = f" · Distance: {item.distance:.3f}" if item.distance is not None else ""
                st.caption(f"Chunk index: {item.chunk_index}{dist_part}")
                with st.expander(f"Retrieved text · Chunk {index}", icon=":material/description:"):
                    st.text(item.text)


def _render_agent_pipeline(result: ResearchExecutionResult, cache_hit: bool) -> None:
    """Render each agent's observable deliverable in structured cards."""
    st.caption(
        "Agent content below is observable task output. Hidden reasoning and provider messages are never shown."
    )
    for name, task, icon in [
        ("Web Searcher", "web_search", ":material/travel_explore:"),
        ("Research Analyst", "analysis", ":material/psychology:"),
        ("Technical Writer", "writing", ":material/edit_note:"),
    ]:
        with st.container(border=True):
            st.subheader(f"{name} Output", icon=icon)
            agent = next((item for item in result.agents if item.task_name == task), None)
            if agent is None:
                st.caption("Task output: Not available")
                continue
            c1, c2 = st.columns(2)
            c1.caption(f"Status: {label(agent.status)}")
            c2.caption(f"Model: {optional(agent.model)}")
            if agent.output_text is not None:
                st.markdown(agent.output_text)
            elif cache_hit and agent.status == "NOT_EXECUTED":
                st.caption(f"Not executed — {label(result.cache.status).lower()}.")
            else:
                st.caption(f"{label(agent.status).capitalize()} — {reason(agent.reason)}.")


def _render_execution_and_routing(result: ResearchExecutionResult, cache_hit: bool) -> None:
    """Render execution summary metrics, routing policy, cache details, timings, and metadata."""
    route = result.routing

    with st.container(border=True):
        st.subheader("Execution Summary", icon=":material/analytics:")
        fields = [
            ("Request Type", route.complexity if route else "Not available"),
            ("Selected Route", label(route.selected_route if route else None)),
            ("Cache", label(result.cache.status)),
            (
                "Local RAG",
                "USED"
                if result.rag.used
                else "DISABLED"
                if result.rag.status == "DISABLED"
                else "NOT USED",
            ),
            ("Web Search", "USED" if result.web.used else "NOT USED"),
            ("RAG chunks", str(result.rag.chunk_count)),
            ("Web results", str(result.web.total_results)),
            ("Total runtime", duration(result.timings.total_ms, missing="Not available")),
            ("Tokens", tokens(result.usage.total_tokens)),
        ]
        for start in range(0, len(fields), 3):
            for column, (name, value) in zip(st.columns(3), fields[start : start + 3]):
                column.metric(name, value, border=True)

    left_col, right_col = st.columns(2, gap="medium")

    with left_col:
        with st.container(border=True):
            st.subheader("Routing Decision", icon=":material/alt_route:")
            if route is None:
                st.caption("Routing decision: Not available")
            else:
                lines = [
                    f"- Requested mode: `{label(route.requested_mode)}`",
                    f"- Selected route: `{label(route.selected_route)}`",
                    f"- Request Type: `{route.complexity}`",
                    f"- Complexity score: `{route.score}`",
                    f"- Quality threshold: {route.threshold}",
                    f"- Router policy version: {route.policy_version}",
                ]
                st.markdown("\n".join(lines))
                st.caption("Routing reasons")
                for explanation in route.reasons:
                    st.caption(f"• {explanation}")

        with st.container(border=True):
            st.subheader("Semantic Cache", icon=":material/bolt:")
            cache_lines = [f"- Status: `{label(result.cache.status)}`"]
            if result.cache.similarity is not None:
                cache_lines.append(f"- Similarity: `{result.cache.similarity:.3f}`")
            if result.cache.distance is not None:
                cache_lines.append(f"- Distance: `{result.cache.distance:.3f}`")
            threshold = result.cache.threshold
            cache_lines.append(
                f"- Configured threshold: > {threshold:g}"
                if threshold is not None
                else "- Configured threshold: Not available"
            )
            if result.cache.reason:
                cache_lines.append(f"- Reason: {reason(result.cache.reason)}")
            st.markdown("\n".join(cache_lines))
            if cache_hit:
                st.info("Full research pipeline bypassed.")
                st.caption("Crew: Not executed · DDGS: Not executed · RAG: Not executed")

    with right_col:
        with st.container(border=True):
            st.subheader("Execution Timings", icon=":material/timer:")
            timing_lines = [
                f"- {name}: {duration(value)}"
                for name, value in [
                    ("Routing", result.timings.routing_ms),
                    ("Cache lookup", result.timings.cache_lookup_ms),
                    ("RAG retrieval", result.timings.rag_retrieval_ms),
                    ("Web search", result.timings.web_search_ms),
                    ("Crew", result.timings.crew_ms),
                    ("Total", result.timings.total_ms),
                ]
            ]
            st.markdown("\n".join(timing_lines))
            st.caption("Web search time is included in Crew time; stage timings are not additive.")
            usage_lines = [
                f"- {name}: {tokens(value)}"
                for name, value in [
                    ("Input tokens", result.usage.input_tokens),
                    ("Output tokens", result.usage.output_tokens),
                    ("Total tokens", result.usage.total_tokens),
                ]
            ]
            st.markdown("\n".join(usage_lines))

        with st.container(border=True):
            st.subheader("Request Details", icon=":material/fingerprint:")
            st.markdown(
                "\n".join(
                    [
                        f"- Request ID: `{result.request_id}`",
                        f"- Start time (UTC): `{result.started_at}`",
                        f"- End time (UTC): {optional(result.finished_at)}",
                        f"- Metrics persisted: {'Yes' if result.metrics_persisted else 'No'}",
                    ]
                )
            )


def render_research_console(result: ResearchExecutionResult) -> None:
    """Render the complete research result in an answer-first SaaS layout."""
    cache_hit = result.cache.status in ("EXACT_HIT", "SEMANTIC_HIT")

    _render_result_header(result)

    for warning in result.warnings:
        st.warning(warning)
    if result.status == "ERROR":
        # The backend's error answer can contain arbitrary exception text.
        # Its error_type is the public exception class / response category.
        st.error(
            "Research could not be completed. Check Ollama and your internet connection, then try again."
        )
        st.caption(f"Error type: {optional(result.error_type)}")

    with st.container(border=True):
        st.subheader("Final Research Answer", icon=":material/article:")
        if result.status == "ERROR":
            st.caption("No completed research answer is available for this failed request.")
        elif result.final_answer:
            st.markdown(result.final_answer)
        else:
            st.caption("No final answer was reported.")

    sources_tab, agents_tab, details_tab = st.tabs(
        ["Sources & Evidence", "Agent Pipeline", "Execution & Routing"]
    )
    with sources_tab:
        _render_sources_and_evidence(result)
    with agents_tab:
        _render_agent_pipeline(result, cache_hit)
    with details_tab:
        _render_execution_and_routing(result, cache_hit)
