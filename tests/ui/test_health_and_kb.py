"""Tests for system health checks, Knowledge Base tab, templates, and session history."""

import io
import json
from pathlib import Path
import tempfile
from unittest.mock import Mock, patch

import pytest
from streamlit.testing.v1 import AppTest

from rag.embeddings import EmbeddingError
from rag.models import DocumentChunk, RetrievedChunk
from rag.vector_store import ChromaVectorStore
from tests.rag.helpers import FakeEmbeddingProvider
from tests.ui.fixtures import execution_result
from ui.health import run_health_checks


APP = str(Path(__file__).resolve().parents[2] / "app.py")


class _FakeHTTPResponse:
    def __init__(self, payload: dict):
        self._buf = io.BytesIO(json.dumps(payload).encode("utf-8"))

    def read(self) -> bytes:
        return self._buf.read()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_health_checks_cover_all_required_models_and_offline_state():
    full_models = {
        "models": [
            {"name": "qwen2.5:3b"},
            {"name": "qwen3:1.7b"},
            {"name": "qwen3-embedding:0.6b"},
        ]
    }
    service = Mock(count=Mock(return_value=5))
    with patch("ui.health.urlopen", return_value=_FakeHTTPResponse(full_models)), \
         patch("rag.context.get_default_rag_service", return_value=service), \
         patch("ui.health.socket.create_connection"):
        health = run_health_checks()
    assert health.overall == "healthy"
    assert health.ollama.status == "healthy"
    assert health.chromadb.status == "healthy"
    assert health.ddgs.status == "healthy"

    missing_embed = {"models": [{"name": "qwen2.5:3b"}, {"name": "qwen3:1.7b"}]}
    with patch("ui.health.urlopen", return_value=_FakeHTTPResponse(missing_embed)), \
         patch("rag.context.get_default_rag_service", return_value=service), \
         patch("ui.health.socket.create_connection"):
        degraded = run_health_checks()
    assert degraded.ollama.status == "degraded"
    assert "qwen3-embedding:0.6b" in degraded.ollama.details["missing"]
    assert degraded.overall == "degraded"

    with patch("ui.health.urlopen", side_effect=OSError("down")), \
         patch("rag.context.get_default_rag_service", side_effect=RuntimeError("down")), \
         patch("ui.health.socket.create_connection", side_effect=OSError("down")):
        offline = run_health_checks()
    assert offline.overall == "offline"


def test_vector_store_list_documents_aggregates_chunks_and_pages():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        store = ChromaVectorStore(Path(tmp) / "chroma")
        provider = FakeEmbeddingProvider()
        chunks = [
            DocumentChunk("1", "Alpha text", "report.pdf", 1, 0),
            DocumentChunk("2", "Beta text", "report.pdf", 2, 1),
            DocumentChunk("3", "Gamma text", "report.pdf", 2, 2),
            DocumentChunk("4", "Notes text", "notes.md", None, 0),
        ]
        vectors = provider.embed_texts([c.text for c in chunks])
        store.upsert(chunks, vectors)
        docs = store.list_documents()
    assert docs == [
        {"source": "notes.md", "chunks": 1, "pages": 0},
        {"source": "report.pdf", "chunks": 3, "pages": 2},
    ]


def test_knowledge_base_tab_inventory_retrieval_and_embedding_error():
    service = Mock()
    service.count.return_value = 3
    service.list_documents.return_value = [
        {"source": "notes.md", "chunks": 1, "pages": 0},
        {"source": "paper.pdf", "chunks": 2, "pages": 2},
    ]
    service.retrieve.return_value = [
        RetrievedChunk("Protocol Cedar-47 spec", "paper.pdf", 2, 1, 0.15),
    ]

    with patch("rag.context.get_default_rag_service", return_value=service):
        app = AppTest.from_file(APP, default_timeout=30).run()
        app.button(key="nav_kb").click().run()
        app.text_input(key="kb_search_query").set_value("Cedar-47")
        next(b for b in app.button if b.label == "Search Knowledge Base").click().run()

    assert not app.exception
    service.retrieve.assert_called_once_with("Cedar-47", top_k=4)
    text = "\n".join(el.value for el in app.text)
    assert "Protocol Cedar-47 spec" in text

    service.retrieve.side_effect = EmbeddingError("Ollama offline")
    with patch("rag.context.get_default_rag_service", return_value=service):
        app = AppTest.from_file(APP, default_timeout=30).run()
        app.button(key="nav_kb").click().run()
        app.text_input(key="kb_search_query").set_value("Cedar-47")
        next(b for b in app.button if b.label == "Search Knowledge Base").click().run()
    assert not app.exception
    assert any("Ollama" in err.value for err in app.error)


def test_query_template_prefill_and_session_history():
    result = execution_result()
    result.query = "Original researched query"
    service = Mock(count=Mock(return_value=0), list_documents=Mock(return_value=[]))

    with patch("rag.context.get_default_rag_service", return_value=service), \
         patch("agents.run_research_detailed", return_value=result):
        app = AppTest.from_file(APP, default_timeout=30).run()
        next(b for b in app.button if b.label == "Model Context Protocol").click().run()
        assert "Model Context Protocol" in app.text_area(key="research_query").value

        app.text_area(key="research_query").set_value("Original researched query")
        next(b for b in app.button if b.label == "Start Research").click().run()
        assert len(app.session_state.research_history) == 1
        assert app.session_state.research_execution.query == "Original researched query"
