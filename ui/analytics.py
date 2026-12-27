"""Operational history and Altair visualizations through MetricsStore's public API only."""

from collections import Counter
import logging

import altair as alt
import pandas as pd
import streamlit as st

from observability import store as metrics_store
from ui.formatting import duration, markdown_table, rate, recent_rows
from ui.theme import render_page_header


logger = logging.getLogger(__name__)


def _render_operational_charts(recent: list[dict]) -> None:
    """Render clean Altair charts strictly from measured operational fields."""
    chronological = list(reversed(recent))
    latencies = [row["total_ms"] / 1000.0 for row in chronological if row.get("total_ms") is not None]
    cache_statuses = [row["cache_status"] for row in chronological if row.get("cache_status")]

    if not latencies and not cache_statuses:
        return

    chart_col1, chart_col2 = st.columns(2, gap="medium")
    with chart_col1:
        if latencies:
            with st.container(border=True):
                st.subheader("Latency Trend (Recent)", icon=":material/show_chart:")
                df_latency = pd.DataFrame(
                    {
                        "Request": list(range(1, len(latencies) + 1)),
                        "Latency (s)": [round(val, 2) for val in latencies],
                    }
                )
                chart = (
                    alt.Chart(df_latency)
                    .mark_bar(color="#4F46E5", cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
                    .encode(
                        x=alt.X(
                            "Request:O",
                            title="Recent Request Order (Oldest → Newest)",
                            axis=alt.Axis(labelAngle=0, labelColor="#64748B", titleColor="#475569", domainColor="#E2E8F0"),
                        ),
                        y=alt.Y(
                            "Latency (s):Q",
                            title="Total Runtime (seconds)",
                            axis=alt.Axis(gridColor="#F1F5F9", labelColor="#64748B", titleColor="#475569", domain=False, tickColor="#E2E8F0"),
                        ),
                        tooltip=["Request", "Latency (s)"],
                    )
                    .properties(height=250)
                    .configure_view(strokeWidth=0)
                )
                st.altair_chart(chart, width="stretch")

    with chart_col2:
        if cache_statuses:
            with st.container(border=True):
                st.subheader("Cache Outcomes (Recent)", icon=":material/donut_small:")
                counts = Counter(cache_statuses)
                df_cache = pd.DataFrame(
                    [
                        {"Outcome": k.replace("_", " "), "Requests": v}
                        for k, v in sorted(counts.items(), key=lambda pair: -pair[1])
                    ]
                )
                chart = (
                    alt.Chart(df_cache)
                    .mark_bar(color="#0F172A", cornerRadiusTopRight=5, cornerRadiusBottomRight=5)
                    .encode(
                        y=alt.Y(
                            "Outcome:N",
                            sort="-x",
                            title=None,
                            axis=alt.Axis(labelColor="#334155", domainColor="#E2E8F0", tickSize=0),
                        ),
                        x=alt.X(
                            "Requests:Q",
                            title="Request Count",
                            axis=alt.Axis(gridColor="#F1F5F9", labelColor="#64748B", titleColor="#475569", domain=False, tickMinStep=1),
                        ),
                        tooltip=["Outcome", "Requests"],
                    )
                    .properties(height=250)
                    .configure_view(strokeWidth=0)
                )
                st.altair_chart(chart, width="stretch")


def render_analytics() -> None:
    """Render operational summary metrics, charts, and recent anonymized request logs."""
    render_page_header(
        "Analytics",
        "Operational telemetry, latency percentiles, routing distribution, and cache efficiency.",
        eyebrow="Observability",
    )

    info_col, action_col = st.columns([4, 1.15], vertical_alignment="center")
    with info_col:
        st.caption(
            "Operational history only. Queries, answers, agent output, and evidence are not stored in analytics."
        )
    with action_col:
        st.button(
            "Refresh Analytics",
            key="refresh_analytics",
            icon=":material/refresh:",
            width="stretch",
        )

    try:
        store = metrics_store.get_default_metrics_store()
        summary = store.summary()
        recent = store.recent(limit=20)
    except Exception as exc:
        logger.warning("Analytics metrics unavailable (%s): %s", type(exc).__name__, exc)
        st.warning("Research metrics are unavailable. Research remains available; try refreshing analytics later.")
        return

    fields = [
        ("Total Requests", summary["total_requests"]),
        ("Successful Requests", summary["successful_requests"]),
        ("Failed Requests", summary["failed_requests"]),
        ("Cache Hit Rate", rate(summary["cache_hit_rate"])),
    ]
    for column, (name, value) in zip(st.columns(4), fields):
        column.metric(name, value, border=True)

    for column, (name, key) in zip(
        st.columns(3),
        [
            ("Average Latency", "average_latency_ms"),
            ("P50 Latency", "p50_latency_ms"),
            ("P95 Latency", "p95_latency_ms"),
        ],
    ):
        column.metric(name, duration(summary[key], missing="Not available"), border=True)

    if summary["total_requests"] == 0:
        st.info("No research metrics have been recorded yet.")
        return

    route_column, cache_column = st.columns(2, gap="medium")
    with route_column, st.container(border=True):
        st.subheader("Route Usage", icon=":material/alt_route:")
        st.markdown(
            markdown_table(
                [
                    {"Route": "FAST", "Requests": summary["fast_count"]},
                    {"Route": "QUALITY", "Requests": summary["quality_count"]},
                ]
            )
        )
        st.caption("Distribution of requests dispatched to Fast vs. Quality synthesis pipelines.")

    with cache_column, st.container(border=True):
        st.subheader("Cache Usage", icon=":material/bolt:")
        c1, c2 = st.columns(2)
        c1.metric("Cache hits", summary["cache_hits"], border=True)
        c2.metric("Cache lookups", summary["cache_lookups"], border=True)
        st.caption(
            "Hit rate uses eligible lookups (EMPTY, MISS, EXACT HIT, SEMANTIC HIT). "
            "Disabled, bypassed, and failed lookups are excluded."
        )

    with st.container(border=True):
        st.subheader("Evidence Usage", icon=":material/fact_check:")
        for column, (name, key) in zip(
            st.columns(3),
            [
                ("Requests using RAG", "rag_usage_count"),
                ("Requests using DDGS", "ddgs_usage_count"),
                ("DDGS calls", "ddgs_call_count"),
            ],
        ):
            column.metric(name, summary[key], border=True)

    _render_operational_charts(recent)

    with st.container(border=True):
        st.subheader("Recent Requests", icon=":material/history:")
        st.caption(
            "Latest 20 requests, newest first. Query identity is a 10-character hash prefix; timestamps are UTC."
        )
        st.markdown(markdown_table(recent_rows(recent)))
        st.caption(
            "Summary cards cover all recorded requests; recent requests show at most 20. "
            "The Total Time column contains each measured latency."
        )
