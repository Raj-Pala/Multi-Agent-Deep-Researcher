"""Knowledge Base & Document Intelligence page."""

import logging
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

from rag import context as rag_context
from rag.context import (
    DEFAULT_MAX_DISTANCE,
    DEFAULT_TOP_K,
    source_name,
)
from rag.embeddings import EmbeddingError
from rag.loaders import DocumentLoadError
from semantic_cache.models import EMBEDDING_MODEL
from ui.theme import render_page_header


logger = logging.getLogger(__name__)


def render_knowledge_base_page() -> None:
    """Render document upload, corpus inventory, and live semantic retrieval."""
    render_page_header(
        "Knowledge Base",
        "Ingest local PDF, TXT, or Markdown documents into ChromaDB and test semantic retrieval.",
        eyebrow="Corpus Management",
    )

    try:
        service = rag_context.get_default_rag_service()
    except Exception as exc:
        logger.warning("Knowledge base unavailable (%s): %s", type(exc).__name__, exc)
        st.warning("Knowledge base unavailable. Check local ChromaDB storage and try again.")
        return

    upload_col, stats_col = st.columns([3, 2], gap="large")

    with upload_col, st.container(border=True):
        st.subheader("Upload Documents", icon=":material/upload_file:")
        st.caption(
            "Files are chunked locally and embedded via Ollama. "
            "Supported formats: text-extractable PDF (no OCR) and UTF-8 TXT or Markdown."
        )
        uploads = st.file_uploader(
            "Select PDF, TXT, or Markdown files",
            type=["pdf", "txt", "md"],
            accept_multiple_files=True,
            key="knowledge_files",
        )
        add = st.button(
            "Add to Knowledge Base",
            key="add_documents",
            type="primary",
            icon=":material/add_circle:",
            width="stretch",
        )
        if add:
            if not uploads:
                st.warning("Choose documents to add first.")
            for upload in uploads or []:
                name = source_name(upload.name)
                try:
                    # Keep raw uploads only while the loader reads them. Stable
                    # source identity keeps citations and repeat upserts useful.
                    with TemporaryDirectory(prefix="research_upload_") as directory:
                        path = Path(directory) / name
                        path.write_bytes(upload.getvalue())
                        with st.spinner(f"Chunking and embedding {name}..."):
                            count = service.ingest_file(path, source=name)
                    st.success(f"{name}: processed {count} chunks.")
                    st.session_state.pop("system_health", None)
                except (DocumentLoadError, ValueError) as exc:
                    logger.warning("Document ingestion rejected for %s: %s", name, exc)
                    st.error(f"Could not add {name}: {exc}")
                except EmbeddingError as exc:
                    logger.warning("Embedding failed during ingestion of %s: %s", name, exc)
                    st.error(
                        f"Could not add {name}: local embedding service is unavailable. "
                        f"Ensure Ollama is running with `{EMBEDDING_MODEL}`."
                    )
                except Exception as exc:
                    logger.warning(
                        "Unexpected ingestion error for %s (%s): %s",
                        name,
                        type(exc).__name__,
                        exc,
                    )
                    st.error(f"Could not add {name}. Check the file and local embedding service.")

    try:
        chunk_count = service.count()
    except Exception as exc:
        logger.warning("Could not read corpus status (%s): %s", type(exc).__name__, exc)
        st.warning("Could not read corpus status. Check local storage.")
        return

    docs: list[dict] = []
    if hasattr(service, "list_documents"):
        try:
            raw_docs = service.list_documents()
            if isinstance(raw_docs, list):
                docs = raw_docs
        except Exception as exc:
            logger.warning("Could not list indexed documents (%s): %s", type(exc).__name__, exc)

    with stats_col, st.container(border=True):
        st.subheader("Corpus Summary", icon=":material/database:")
        r1c1, r1c2 = st.columns(2)
        r1c1.metric(
            "Documents",
            len(docs) if docs else (0 if chunk_count == 0 else "Unknown"),
            border=True,
        )
        r1c2.metric("Chunks", f"{chunk_count:,}", border=True)

        r2c1, r2c2 = st.columns(2)
        r2c1.metric("Top-K", str(DEFAULT_TOP_K), border=True)
        r2c2.metric("Max Distance", f"{DEFAULT_MAX_DISTANCE:.2f}", border=True)

        st.caption(f"Stored chunks: {chunk_count}")
        st.caption(f"Embedding model: `{EMBEDDING_MODEL}`")

    with st.container(border=True):
        st.subheader("Indexed Documents", icon=":material/folder_open:")
        if chunk_count == 0:
            st.info(
                "No documents indexed yet. Upload PDF, TXT, or Markdown files above to build your local corpus."
            )
        elif docs:
            st.dataframe(
                [
                    {
                        "Document": source_name(str(doc["source"])),
                        "Chunks": doc["chunks"],
                        "Pages": str(doc["pages"]) if doc.get("pages") else "N/A",
                    }
                    for doc in docs
                ],
                column_config={
                    "Document": st.column_config.TextColumn("Document", width="large"),
                    "Chunks": st.column_config.NumberColumn("Chunks", format="%d"),
                    "Pages": st.column_config.TextColumn("Pages"),
                },
                width="stretch",
                hide_index=True,
            )
        else:
            st.caption(f"{chunk_count:,} chunks are currently stored in ChromaDB.")

    with st.container(border=True):
        st.subheader("Retrieval Inspector", icon=":material/manage_search:")
        st.caption(
            f"Verify real semantic search against ChromaDB using `{EMBEDDING_MODEL}` before running research."
        )
        with st.form("kb_search_form", border=False):
            q_col, b_col = st.columns([4, 1.2], vertical_alignment="bottom")
            with q_col:
                kb_query = st.text_input(
                    "Search query",
                    placeholder="Ask a question to inspect top matching chunks...",
                    key="kb_search_query",
                    label_visibility="collapsed",
                )
            with b_col:
                kb_submitted = st.form_submit_button(
                    "Search Knowledge Base",
                    icon=":material/search:",
                    width="stretch",
                )

        if kb_submitted:
            clean_query = kb_query.strip()
            if not clean_query:
                st.warning("Enter a search phrase to query the knowledge base.")
            elif chunk_count == 0:
                st.info("No documents are indexed yet. Upload documents above first.")
            else:
                try:
                    with st.spinner("Searching local knowledge base..."):
                        chunks = service.retrieve(clean_query, top_k=DEFAULT_TOP_K)
                    if not chunks:
                        st.info("No chunks matched your query.")
                    else:
                        relevant_count = sum(
                            1
                            for c in chunks
                            if c.distance is not None and c.distance <= DEFAULT_MAX_DISTANCE
                        )
                        st.caption(
                            f"Returned {len(chunks)} chunks ({relevant_count} within distance threshold {DEFAULT_MAX_DISTANCE:.2f})."
                        )
                        for idx, chunk in enumerate(chunks, 1):
                            is_relevant = (
                                chunk.distance is not None and chunk.distance <= DEFAULT_MAX_DISTANCE
                            )
                            badge_md = ":green-badge[Relevant]" if is_relevant else ":orange-badge[Above threshold]"
                            page_str = f" · Page {chunk.page}" if chunk.page is not None else ""
                            dist_str = (
                                f" · Distance: {chunk.distance:.3f}"
                                if chunk.distance is not None
                                else ""
                            )
                            with st.container(border=True):
                                st.markdown(
                                    f"**Result {idx} · {source_name(chunk.source)}** {badge_md}"
                                )
                                st.caption(f"Chunk {chunk.chunk_index}{page_str}{dist_str}")
                                st.text(chunk.text)
                except EmbeddingError:
                    st.error(
                        "Could not compute query embeddings. Ensure Ollama is running and "
                        f"`{EMBEDDING_MODEL}` is installed."
                    )
                except Exception as exc:
                    logger.warning("Knowledge base retrieval failed (%s): %s", type(exc).__name__, exc)
                    st.error("Knowledge base retrieval failed. Check local storage and Ollama.")
