"""Real-time system health checks for the research pipeline.

Checks Ollama availability and required local models, ChromaDB vector store status,
and DDGS web search connectivity with short timeouts so the UI never hangs.
"""

from dataclasses import dataclass, field
import html
import json
import logging
import socket
import time
from typing import Literal
from urllib.request import Request, urlopen

import streamlit as st

from routing.models import (
    FAST_SYNTHESIS_MODEL,
    QUALITY_SYNTHESIS_MODEL,
    SEARCH_MODEL,
    get_ollama_base_url,
)
from semantic_cache.models import EMBEDDING_MODEL


logger = logging.getLogger(__name__)

HealthLevel = Literal["healthy", "degraded", "offline"]


def _required_ollama_models() -> tuple[str, ...]:
    """Return unique Ollama model tags required by routing, RAG, and cache."""
    candidates = (
        SEARCH_MODEL.removeprefix("ollama/"),
        FAST_SYNTHESIS_MODEL.removeprefix("ollama/"),
        QUALITY_SYNTHESIS_MODEL.removeprefix("ollama/"),
        EMBEDDING_MODEL.removeprefix("ollama/"),
    )
    return tuple(dict.fromkeys(candidates))


@dataclass
class ComponentHealth:
    name: str
    status: HealthLevel = "offline"
    message: str = "Not checked"
    latency_ms: float | None = None
    details: dict = field(default_factory=dict)


@dataclass
class SystemHealth:
    ollama: ComponentHealth = field(default_factory=lambda: ComponentHealth("Ollama"))
    chromadb: ComponentHealth = field(default_factory=lambda: ComponentHealth("ChromaDB"))
    ddgs: ComponentHealth = field(default_factory=lambda: ComponentHealth("DDGS"))
    overall: HealthLevel = "offline"


def _check_ollama() -> ComponentHealth:
    """Check if Ollama is responding and whether required models are pulled."""
    health = ComponentHealth("Ollama")
    base_url = get_ollama_base_url()
    start = time.perf_counter()
    try:
        req = Request(f"{base_url}/api/tags", method="GET")
        with urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read())
        elapsed = (time.perf_counter() - start) * 1000
        models = [m.get("name", "unknown") for m in data.get("models", [])]
        required = _required_ollama_models()
        found_required = [
            m for m in required if any(m == tag or tag.startswith(f"{m}-") for tag in models)
        ]
        missing = [m for m in required if m not in found_required]

        health.latency_ms = elapsed
        health.details = {
            "models_loaded": len(models),
            "models": models[:8],
            "required_found": found_required,
            "missing": missing,
        }
        if missing:
            health.status = "degraded"
            health.message = f"{len(found_required)}/{len(required)} models"
        else:
            health.status = "healthy"
            health.message = f"{len(models)} models ready"
    except Exception as exc:
        logger.warning("Ollama health check failed (%s): %s", type(exc).__name__, exc)
        health.status = "offline"
        health.message = "Unreachable"
        health.latency_ms = (time.perf_counter() - start) * 1000
    return health


def _check_chromadb() -> ComponentHealth:
    """Check ChromaDB / RAG vector store status."""
    health = ComponentHealth("ChromaDB")
    start = time.perf_counter()
    try:
        from rag.context import get_default_rag_service

        service = get_default_rag_service()
        count = service.count()
        elapsed = (time.perf_counter() - start) * 1000
        health.status = "healthy"
        health.message = f"{count:,} chunks"
        health.latency_ms = elapsed
        health.details = {"chunk_count": count}
    except Exception as exc:
        logger.warning("ChromaDB health check failed (%s): %s", type(exc).__name__, exc)
        health.status = "offline"
        health.message = "Unavailable"
        health.latency_ms = (time.perf_counter() - start) * 1000
    return health


def _check_ddgs() -> ComponentHealth:
    """Quick connectivity check for DuckDuckGo web search."""
    health = ComponentHealth("DDGS")
    start = time.perf_counter()
    try:
        with socket.create_connection(("duckduckgo.com", 443), timeout=3):
            pass
        elapsed = (time.perf_counter() - start) * 1000
        health.status = "healthy"
        health.message = "Reachable"
        health.latency_ms = elapsed
    except Exception as exc:
        logger.warning("DDGS connectivity check failed (%s): %s", type(exc).__name__, exc)
        elapsed = (time.perf_counter() - start) * 1000
        health.status = "offline"
        health.message = "Unreachable"
        health.latency_ms = elapsed
    return health


def run_health_checks() -> SystemHealth:
    """Run all component health checks and compute overall status."""
    system = SystemHealth()
    system.ollama = _check_ollama()
    system.chromadb = _check_chromadb()
    system.ddgs = _check_ddgs()

    statuses = (system.ollama.status, system.chromadb.status, system.ddgs.status)
    if all(s == "healthy" for s in statuses):
        system.overall = "healthy"
    elif all(s == "offline" for s in statuses):
        system.overall = "offline"
    else:
        system.overall = "degraded"
    return system


def render_health_sidebar(health: SystemHealth) -> None:
    """Render a minimal, crisp system health & model status card in the sidebar."""
    status_styles = {
        "healthy": ("#059669", "#ECFDF5", "#A7F3D0", "Operational"),
        "degraded": ("#B45309", "#FFFBEB", "#FDE68A", "Degraded"),
        "offline": ("#DC2626", "#FEF2F2", "#FECACA", "Offline"),
    }

    overall_fg, overall_bg, overall_border, overall_label = status_styles.get(
        health.overall, status_styles["offline"]
    )

    components = [
        ("Ollama LLM", health.ollama),
        ("ChromaDB", health.chromadb),
        ("DuckDuckGo", health.ddgs),
    ]

    rows_html = ""
    for name, comp in components:
        fg, _, _, _ = status_styles.get(comp.status, status_styles["offline"])
        latency = f"{comp.latency_ms:.0f} ms" if comp.latency_ms is not None else "—"
        safe_name = html.escape(name)
        safe_msg = html.escape(comp.message)
        rows_html += (
            f'<div class="sb-health-row">'
            f'<div class="sb-health-left">'
            f'<span class="sb-health-dot" style="background:{fg};box-shadow:0 0 0 3px {fg}22;"></span>'
            f'<span class="sb-health-name">{safe_name}</span>'
            f'</div>'
            f'<div style="text-align:right;">'
            f'<span class="sb-health-msg">{safe_msg}</span>'
            f'<span class="sb-health-lat">{latency}</span>'
            f'</div>'
            f'</div>'
        )

    st.html(
        f"""
        <div class="nav-section-label">Infrastructure</div>
        <div class="sb-card">
            <div class="sb-card-header">
                <span class="sb-card-title">System Status</span>
                <span style="
                    font-size:0.68rem;font-weight:600;color:{overall_fg};
                    background:{overall_bg};border:1px solid {overall_border};
                    padding:1px 8px;border-radius:999px;
                ">{overall_label}</span>
            </div>
            {rows_html}
        </div>
        """
    )

    if health.ollama.status != "offline" and health.ollama.details.get("models"):
        with st.expander("Local Models", icon=":material/memory:", expanded=False):
            for model in health.ollama.details["models"]:
                st.caption(f"`{model}`")
            missing = health.ollama.details.get("missing", [])
            for m in missing:
                st.warning(f"Missing required model: `{m}`")
