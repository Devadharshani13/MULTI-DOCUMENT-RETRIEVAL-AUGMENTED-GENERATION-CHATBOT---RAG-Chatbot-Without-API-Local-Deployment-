"""
app.py — Main Streamlit application for the Multi-Document RAG Chatbot.
Modern dark UI with sidebar dashboard, document management, and chat interface.
"""

import os
import json
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

import streamlit as st

# ─── Page Config (must be FIRST Streamlit call) ───────────────────────────────
st.set_page_config(
    page_title="DocumentChat AI — Multi-Document RAG",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* ── Import Google Font ── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* ── Global ── */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    .stApp {
        background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%);
        min-height: 100vh;
    }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d1117 0%, #161b22 100%);
        border-right: 1px solid #30363d;
    }
    [data-testid="stSidebar"] .stMarkdown h1,
    [data-testid="stSidebar"] .stMarkdown h2,
    [data-testid="stSidebar"] .stMarkdown h3 {
        color: #58a6ff;
    }

    /* ── Metric Cards ── */
    .metric-card {
        background: linear-gradient(135deg, #1c2333 0%, #21262d 100%);
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 16px;
        margin: 8px 0;
        transition: all 0.2s ease;
    }
    .metric-card:hover {
        border-color: #58a6ff;
        box-shadow: 0 0 12px rgba(88, 166, 255, 0.15);
    }
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #58a6ff;
        line-height: 1;
    }
    .metric-label {
        font-size: 0.75rem;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-top: 4px;
    }

    /* ── Chat Messages ── */
    [data-testid="stChatMessage"] {
        background: linear-gradient(135deg, #1c2333 0%, #21262d 100%) !important;
        border: 1px solid #30363d !important;
        border-radius: 12px !important;
        padding: 14px 18px !important;
        margin-bottom: 12px !important;
    }
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] li,
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] h1,
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] h2,
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] h3,
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] h4,
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] td,
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] th,
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] strong,
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] em {
        color: #e6edf3 !important;
        font-size: 0.95rem !important;
        line-height: 1.6 !important;
    }
    
    /* Style code blocks in chat for high readability */
    [data-testid="stChatMessage"] pre {
        background-color: #0d1117 !important;
        border: 1px solid #30363d !important;
        border-radius: 8px !important;
        padding: 14px !important;
    }
    [data-testid="stChatMessage"] code {
        background-color: transparent !important;
        color: #e6edf3 !important;
        font-family: 'Courier New', Courier, monospace !important;
    }
    .chat-timestamp {
        font-size: 0.7rem;
        color: #8b949e;
        margin-top: 4px;
    }

    /* ── Source Citation Tags ── */
    .source-tag {
        display: inline-block;
        background: linear-gradient(135deg, #0d2137 0%, #0e2a47 100%);
        border: 1px solid #1f6feb;
        border-radius: 20px;
        padding: 3px 10px;
        font-size: 0.72rem;
        color: #58a6ff;
        margin: 3px 4px 3px 0;
        cursor: pointer;
        transition: all 0.15s ease;
    }
    .source-tag:hover {
        background: #1f6feb;
        color: #ffffff;
    }

    /* ── Status Badges ── */
    .badge-success {
        background: #0d3320;
        color: #3fb950;
        border: 1px solid #238636;
        border-radius: 20px;
        padding: 2px 10px;
        font-size: 0.72rem;
        font-weight: 600;
    }
    .badge-warning {
        background: #2a1a00;
        color: #d29922;
        border: 1px solid #9e6a03;
        border-radius: 20px;
        padding: 2px 10px;
        font-size: 0.72rem;
        font-weight: 600;
    }
    .badge-error {
        background: #3d0000;
        color: #ff7b72;
        border: 1px solid #f85149;
        border-radius: 20px;
        padding: 2px 10px;
        font-size: 0.72rem;
        font-weight: 600;
    }

    /* ── Section Headers ── */
    .section-header {
        font-size: 0.65rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        color: #6e7681;
        border-bottom: 1px solid #21262d;
        padding-bottom: 6px;
        margin: 16px 0 10px 0;
    }

    /* ── Progress Bars ── */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, #1f6feb, #58a6ff);
        border-radius: 4px;
    }

    /* ── Buttons ── */
    .stButton > button {
        background: linear-gradient(135deg, #1f6feb 0%, #388bfd 100%);
        color: #ffffff;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        font-size: 0.85rem;
        padding: 8px 16px;
        transition: all 0.2s ease;
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #388bfd 0%, #58a6ff 100%);
        box-shadow: 0 4px 15px rgba(88, 166, 255, 0.3);
        transform: translateY(-1px);
    }

    /* ── Input fields ── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stChatInput > div > div > input {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        color: #e6edf3;
    }
    .stTextInput > div > div > input:focus,
    .stChatInput > div > div > input:focus {
        border-color: #58a6ff;
        box-shadow: 0 0 0 3px rgba(88, 166, 255, 0.1);
    }

    /* ── File Uploader ── */
    [data-testid="stFileUploader"] {
        background: #0d1117;
        border: 2px dashed #30363d;
        border-radius: 12px;
        transition: border-color 0.2s;
    }
    [data-testid="stFileUploader"]:hover {
        border-color: #58a6ff;
    }

    /* ── Expander ── */
    .streamlit-expanderHeader {
        background: #1c2333;
        border: 1px solid #30363d;
        border-radius: 8px;
        color: #e6edf3 !important;
    }

    /* ── Dividers ── */
    hr {
        border: none;
        border-top: 1px solid #21262d;
        margin: 16px 0;
    }

    /* ── Main title ── */
    .main-title {
        background: linear-gradient(135deg, #58a6ff 0%, #bc8cff 50%, #ff7b72 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.4rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        line-height: 1.2;
    }
    .main-subtitle {
        color: #8b949e;
        font-size: 1rem;
        margin-top: 4px;
    }

    /* ── Capacity bar ── */
    .capacity-row {
        display: flex;
        justify-content: space-between;
        font-size: 0.8rem;
        color: #8b949e;
        margin: 2px 0;
    }
    .capacity-value {
        color: #e6edf3;
        font-weight: 600;
    }

    /* ── Document list row ── */
    .doc-row {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 10px;
        padding: 12px 14px;
        margin: 6px 0;
        transition: border-color 0.2s;
    }
    .doc-row:hover {
        border-color: #58a6ff44;
    }
    .doc-filename {
        font-weight: 600;
        color: #e6edf3;
        font-size: 0.9rem;
    }
    .doc-meta {
        color: #8b949e;
        font-size: 0.75rem;
        margin-top: 3px;
    }

    /* ── Scrollable chat container ── */
    .chat-container {
        max-height: 65vh;
        overflow-y: auto;
        padding: 10px 0;
    }

    /* ── LM Studio status ── */
    .lm-status-ok {
        color: #3fb950;
        font-size: 0.8rem;
    }
    .lm-status-err {
        color: #f85149;
        font-size: 0.8rem;
    }
</style>
""", unsafe_allow_html=True)

import importlib
import core.loaders
import core.chunker
import core.embeddings
import core.vector_store
import core.registry
import core.chat_store
import core.pipelines
import core.viewer
import core

importlib.reload(core.loaders)
importlib.reload(core.chunker)
importlib.reload(core.embeddings)
importlib.reload(core.vector_store)
importlib.reload(core.registry)
importlib.reload(core.chat_store)
importlib.reload(core.pipelines)
importlib.reload(core.viewer)
importlib.reload(core)

from core import (
    LoaderFactory,
    TextChunker,
    EmbeddingEngine,
    VectorStoreManager,
    DocumentRegistry,
    ChatSession,
    ChatStore,
    IngestionPipeline,
    RAGPipeline,
    DocumentViewer,
)

# ─── Core OOP Singletons & Compatibility Wrappers ──────────────────────────────
@st.cache_resource
def get_core_components():
    # Cache Invalidation Version: v3 (capturing response usage metadata)
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    documents_dir = os.path.join(BASE_DIR, "documents")
    registry_path = os.path.join(documents_dir, "registry.json")
    vector_db_path = os.path.join(BASE_DIR, "vector_db")
    chat_dir = os.path.join(BASE_DIR, "chat_history")
    
    registry_obj = DocumentRegistry(registry_path=registry_path, documents_dir=documents_dir)
    chunker_obj = TextChunker()
    embeddings_obj = EmbeddingEngine()
    vector_store_obj = VectorStoreManager(db_path=vector_db_path)
    chat_store_obj = ChatStore(chat_dir=chat_dir)
    
    ingestion_pipeline_obj = IngestionPipeline(
        registry=registry_obj,
        chunker=chunker_obj,
        embeddings=embeddings_obj,
        vector_store=vector_store_obj,
        documents_dir=documents_dir
    )
    rag_pipeline_obj = RAGPipeline(
        embeddings=embeddings_obj,
        vector_store=vector_store_obj
    )
    return registry_obj, vector_store_obj, chat_store_obj, ingestion_pipeline_obj, rag_pipeline_obj

registry, vector_store, chat_store, ingestion_pipeline, rag_pipeline = get_core_components()

# Compatibility functions for the UI layer
def test_llm_connection():
    return rag_pipeline.test_llm_connection()

def ingest_file(filepath: str, original_filename: Optional[str] = None, force_reindex: bool = False):
    return ingestion_pipeline.ingest_file(filepath, original_filename=original_filename, force_reindex=force_reindex)

def generate_answer(query: str, chat_history: Optional[List[Dict[str, str]]] = None):
    res = rag_pipeline.generate_answer(query, chat_history=chat_history)
    if len(res) == 3:
        return res[0], res[1], res[2], None
    return res

def get_all_documents():
    return registry.get_all_documents()

def get_registry_stats():
    return registry.get_registry_stats()

def unregister_document(file_hash: str):
    return registry.unregister_document(file_hash)

def get_document_by_hash(file_hash: str):
    return registry.get_document_by_hash(file_hash)

def get_collection_stats():
    return vector_store.get_collection_stats()

def delete_by_file_hash(file_hash: str):
    return vector_store.delete_by_file_hash(file_hash)

def show_document_viewer_modal(filename: str, filepath: str, page_number: int = 1, doc_type: str = "pdf", caller: str = ""):
    return DocumentViewer.show_document_viewer_modal(
        filename=filename, filepath=filepath, page_number=page_number, doc_type=doc_type, caller=caller
    )

def create_session(title: str = ""):
    session = chat_store.create_session(title=title)
    return session.session_id

def load_session(session_id: str):
    session = chat_store.load_session(session_id)
    return session.to_dict() if session else None

def get_messages(session_id: str):
    session = chat_store.load_session(session_id)
    return session.messages if session else []

def append_message(session_id: str, message: Dict[str, Any]):
    return chat_store.append_message(session_id, message)

def save_full_session(session_id: str, messages: List[Dict[str, Any]]):
    session = chat_store.load_session(session_id)
    if session is None:
        session = ChatSession(session_id=session_id)
    session.messages = messages
    return chat_store.save_session(session)

def list_sessions():
    return chat_store.list_sessions()

def delete_session(session_id: str):
    return chat_store.delete_session(session_id)

def rename_session(session_id: str, new_title: str):
    return chat_store.rename_session(session_id, new_title)

def export_session_json(session_id: str):
    return chat_store.export_session_json(session_id)

def export_session_text(session_id: str):
    return chat_store.export_session_text(session_id)

def get_chat_stats():
    return chat_store.get_chat_stats()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCUMENTS_DIR = os.path.join(BASE_DIR, "documents")
VECTOR_DB_PATH = os.path.join(BASE_DIR, "vector_db")
COLLECTION_NAME = "rag_documents"


# ─── Session State Init ───────────────────────────────────────────────────────
def init_session_state():
    defaults = {
        "chat_history":       [],     # in-memory mirror of current session msgs
        "current_session_id": None,   # active chat session ID
        "session_loaded":     False,  # flag: session already loaded from disk
        "viewer_open":        False,
        "viewer_filename":    "",
        "viewer_filepath":    "",
        "viewer_page":        1,
        "viewer_doc_type":    "pdf",
        "viewer_text":        "",
        "last_upload_status": [],
        "active_tab":         "chat",
        "rename_mode":        None,   # session_id being renamed
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

    # Auto-create a session on very first run
    if st.session_state.current_session_id is None:
        sid = create_session()
        st.session_state.current_session_id = sid
        st.session_state.chat_history = []
        st.session_state.session_loaded = True


init_session_state()


# ─── Helper Functions ─────────────────────────────────────────────────────────
def format_bytes(b: float) -> str:
    if b < 1024:
        return f"{b:.0f} B"
    elif b < 1024 ** 2:
        return f"{b/1024:.1f} KB"
    elif b < 1024 ** 3:
        return f"{b/(1024**2):.1f} MB"
    else:
        return f"{b/(1024**3):.2f} GB"


def get_disk_free_bytes() -> int:
    try:
        usage = shutil.disk_usage(BASE_DIR)
        return usage.free
    except Exception:
        return 0


def get_total_storage_bytes() -> int:
    total = 0
    for path in [VECTOR_DB_PATH, DOCUMENTS_DIR]:
        if os.path.exists(path):
            for dirpath, _, filenames in os.walk(path):
                for fn in filenames:
                    try:
                        total += os.path.getsize(os.path.join(dirpath, fn))
                    except OSError:
                        pass
    return total


def export_chat_as_json() -> str:
    return json.dumps(st.session_state.chat_history, indent=2, ensure_ascii=False)


def export_chat_as_text() -> str:
    lines = []
    for msg in st.session_state.chat_history:
        ts = msg.get("timestamp", "")
        role = msg.get("role", "").upper()
        content = msg.get("content", "")
        lines.append(f"[{ts}] {role}: {content}")
        sources = msg.get("sources", [])
        if sources:
            src_list = ", ".join(
                f"{s['filename']} (p.{s['page_number']})" for s in sources
            )
            lines.append(f"  Sources: {src_list}")
        lines.append("")
    return "\n".join(lines)


def doc_type_emoji(doc_type: str) -> str:
    mapping = {
        "pdf": "📄",
        "docx": "📝",
        "txt": "📃",
        "csv": "📊",
        "xlsx": "📈",
        "xls": "📈",
        "png": "🖼️",
        "jpg": "🖼️",
        "jpeg": "🖼️",
        "pptx": "📙",
        "ppt": "📙",
    }
    return mapping.get(doc_type.lower(), "📁")


# ─── Sidebar ──────────────────────────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:
        # ── Logo & Title ──
        st.markdown("""
        <div style="text-align:center; padding: 16px 0 8px 0;">
            <div style="font-size:2.5rem;">🧠</div>
            <div style="font-size:1.1rem; font-weight:700; color:#58a6ff; letter-spacing:-0.01em;">DocuChat AI</div>
            <div style="font-size:0.7rem; color:#6e7681; margin-top:2px;">Multi-Document RAG</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # ── LM Studio Connection Status ──
        st.markdown('<div class="section-header">🔌 LM Studio Status</div>', unsafe_allow_html=True)
        if st.button("🔄 Check Connection", use_container_width=True, key="btn_check_llm"):
            ok, msg = test_llm_connection()
            if ok:
                st.success(msg)
            else:
                st.error(msg)

        if st.button("🧹 Clear App Cache", use_container_width=True, key="btn_clear_cache"):
            st.cache_resource.clear()
            st.success("App cache cleared successfully!")
            st.rerun()

        st.markdown("---")

        # ── Document Upload ──
        st.markdown('<div class="section-header">📤 Upload Documents</div>', unsafe_allow_html=True)
        uploaded_files = st.file_uploader(
            "Drop files here",
            type=["pdf", "docx", "txt", "csv", "xlsx", "xls", "png", "jpg", "jpeg", "ppt", "pptx"],
            accept_multiple_files=True,
            label_visibility="collapsed",
            key="file_uploader",
        )

        if uploaded_files:
            if st.button("🚀 Ingest Documents", use_container_width=True, key="btn_ingest"):
                results = []
                progress = st.progress(0, text="Processing...")
                for i, uf in enumerate(uploaded_files):
                    progress.progress((i + 1) / len(uploaded_files), text=f"Processing {uf.name}...")
                    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uf.name).suffix) as tmp:
                        tmp.write(uf.getvalue())
                        tmp_path = tmp.name
                    try:
                        success, msg, chunks = ingest_file(tmp_path, original_filename=uf.name)
                        results.append((success, msg))
                    except Exception as e:
                        results.append((False, f"❌ Error: {e}"))
                    finally:
                        try:
                            os.unlink(tmp_path)
                        except Exception:
                            pass

                progress.empty()
                st.session_state.last_upload_status = results
                st.rerun()

        # Show last upload results
        if st.session_state.last_upload_status:
            for success, msg in st.session_state.last_upload_status:
                if success:
                    st.success(msg)
                else:
                    st.warning(msg)

        st.markdown("---")

        # ── Dashboard Stats ──
        st.markdown('<div class="section-header">📊 Dashboard</div>', unsafe_allow_html=True)

        # Safe defaults — always defined before rendering
        reg_stats = {
            "total_documents": 0, "total_chunks": 0, "total_pages": 0,
            "document_types": {}, "last_upload_timestamp": None,
            "docs_size_bytes": 0, "docs_size_mb": 0.0,
        }
        col_stats = {
            "total_vectors": 0, "db_size_bytes": 0, "db_size_mb": 0.0,
            "collection_name": COLLECTION_NAME, "vector_db_path": VECTOR_DB_PATH,
        }
        try:
            reg_stats = get_registry_stats()
            col_stats = get_collection_stats()
        except Exception as e:
            st.caption(f"⚠️ DB initialising… ({type(e).__name__})")

        # Metrics grid — always rendered with safe values
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{reg_stats['total_documents']}</div>
                <div class="metric-label">Documents</div>
            </div>
            """, unsafe_allow_html=True)
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{col_stats['total_vectors']:,}</div>
                <div class="metric-label">Vectors</div>
            </div>
            """, unsafe_allow_html=True)
        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{reg_stats['total_chunks']:,}</div>
                <div class="metric-label">Chunks</div>
            </div>
            """, unsafe_allow_html=True)
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{col_stats['db_size_mb']}</div>
                <div class="metric-label">DB (MB)</div>
            </div>
            """, unsafe_allow_html=True)

        # Doc types
        if reg_stats.get("document_types"):
            st.markdown('<div class="section-header">📁 Document Types</div>', unsafe_allow_html=True)
            for dtype, count in sorted(reg_stats["document_types"].items()):
                emoji = doc_type_emoji(dtype)
                st.markdown(f"<small>{emoji} **{dtype.upper()}** — {count} file{'s' if count > 1 else ''}</small>", unsafe_allow_html=True)

        # Last upload
        if reg_stats.get("last_upload_timestamp"):
            try:
                dt = datetime.fromisoformat(reg_stats["last_upload_timestamp"])
                last_up = dt.strftime("%b %d, %Y %H:%M")
            except Exception:
                last_up = reg_stats["last_upload_timestamp"]
            st.markdown(f"<small>🕐 Last upload: **{last_up}**</small>", unsafe_allow_html=True)

        st.markdown("---")

        # ── Storage Info ──  (reuses reg_stats / col_stats already loaded above)
        st.markdown('<div class="section-header">💾 Storage Information</div>', unsafe_allow_html=True)
        try:
            vdb_bytes = col_stats["db_size_bytes"]
            docs_bytes = reg_stats.get("docs_size_bytes", 0)
            total_bytes = vdb_bytes + docs_bytes
            free_bytes = get_disk_free_bytes()

            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:0.75rem; color:#8b949e; margin-bottom:8px;">Vector Database</div>
                <div style="font-size:1.2rem; font-weight:700; color:#58a6ff;">{format_bytes(vdb_bytes)}</div>
                <div style="font-size:0.75rem; color:#8b949e; margin-top:6px;">Documents Folder</div>
                <div style="font-size:1.2rem; font-weight:700; color:#bc8cff;">{format_bytes(docs_bytes)}</div>
                <hr style="margin:8px 0;">
                <div style="font-size:0.75rem; color:#8b949e;">Total Storage</div>
                <div style="font-size:1.4rem; font-weight:700; color:#e6edf3;">{format_bytes(total_bytes)}</div>
            </div>
            """, unsafe_allow_html=True)

            # ── Scalability Section ──
            st.markdown('<div class="section-header">📈 Scalability</div>', unsafe_allow_html=True)

            total_vectors = col_stats["total_vectors"]
            bytes_per_chunk = (vdb_bytes / total_vectors) if (total_vectors > 0 and vdb_bytes > 0) else 5000

            def est_storage(chunks):
                return chunks * bytes_per_chunk

            limits = [
                ("10,000 chunks", 10_000),
                ("50,000 chunks", 50_000),
                ("100,000 chunks", 100_000),
            ]
            for label, n in limits:
                est = est_storage(n)
                st.markdown(
                    f"<div class='capacity-row'><span>{label}</span>"
                    f"<span class='capacity-value'>≈ {format_bytes(est)}</span></div>",
                    unsafe_allow_html=True,
                )

            st.markdown(
                f"<div class='capacity-row' style='margin-top:6px;'>"
                f"<span>💿 Free Disk</span>"
                f"<span class='capacity-value' style='color:#3fb950;'>{format_bytes(free_bytes)}</span></div>",
                unsafe_allow_html=True,
            )

            if free_bytes > 0 and bytes_per_chunk > 0:
                max_possible = int(free_bytes / bytes_per_chunk)
                st.markdown(
                    f"<div class='capacity-row'>"
                    f"<span>🚀 Max possible</span>"
                    f"<span class='capacity-value' style='color:#3fb950;'>~{max_possible:,} chunks</span></div>",
                    unsafe_allow_html=True,
                )

        except Exception as e:
            st.caption(f"⚠️ Storage info unavailable ({type(e).__name__})")

        st.markdown("---")


        # ── Chat History ──
        st.markdown('<div class="section-header">💬 Chat History</div>', unsafe_allow_html=True)

        # New Chat button
        if st.button("✏️ New Chat", use_container_width=True, key="btn_new_chat"):
            sid = create_session()
            st.session_state.current_session_id = sid
            st.session_state.chat_history = []
            st.session_state.session_loaded = True
            st.rerun()

        # Current session controls
        cur_sid = st.session_state.current_session_id
        if cur_sid:
            col_clear, col_exp = st.columns(2)
            with col_clear:
                if st.button("🗑️ Clear", use_container_width=True, key="btn_clear_cur"):
                    st.session_state.chat_history = []
                    save_full_session(cur_sid, [])
                    st.rerun()
            with col_exp:
                exp_json = export_session_json(cur_sid)
                st.download_button(
                    "📥 JSON",
                    data=exp_json,
                    file_name=f"chat_{cur_sid}.json",
                    mime="application/json",
                    use_container_width=True,
                    key="btn_exp_json",
                )
            exp_txt = export_session_text(cur_sid)
            st.download_button(
                "📄 Export as TXT",
                data=exp_txt,
                file_name=f"chat_{cur_sid}.txt",
                mime="text/plain",
                use_container_width=True,
                key="btn_exp_txt",
            )

        st.markdown('<div class="section-header" style="margin-top:12px;">🕐 Past Sessions</div>', unsafe_allow_html=True)

        # List all sessions
        all_sessions = list_sessions()
        if not all_sessions:
            st.caption("No past conversations yet.")
        else:
            for s in all_sessions:
                sid        = s["session_id"]
                title      = s["title"] or "Untitled"
                msg_count  = s["message_count"]
                updated    = s["updated_at"]
                is_current = (sid == st.session_state.current_session_id)

                # Format timestamp
                try:
                    dt_str = datetime.fromisoformat(updated).strftime("%b %d, %H:%M")
                except Exception:
                    dt_str = updated[:16]

                # Highlight active session
                border_color = "#58a6ff" if is_current else "#30363d"
                bg_color     = "#0d2137" if is_current else "#161b22"

                st.markdown(f"""
                <div style="background:{bg_color}; border:1px solid {border_color};
                            border-radius:8px; padding:8px 10px; margin:4px 0;">
                    <div style="font-size:0.8rem; font-weight:600; color:#e6edf3;
                                white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                        {"🔵 " if is_current else ""}{title}
                    </div>
                    <div style="font-size:0.7rem; color:#6e7681; margin-top:2px;">
                        {dt_str} &nbsp;·&nbsp; {msg_count} messages
                    </div>
                </div>
                """, unsafe_allow_html=True)

                # Rename mode
                if st.session_state.rename_mode == sid:
                    new_name = st.text_input(
                        "New name",
                        value=title,
                        key=f"rename_input_{sid}",
                        label_visibility="collapsed",
                    )
                    rc1, rc2 = st.columns(2)
                    with rc1:
                        if st.button("✅ Save", key=f"rename_save_{sid}", use_container_width=True):
                            rename_session(sid, new_name)
                            st.session_state.rename_mode = None
                            st.rerun()
                    with rc2:
                        if st.button("✕ Cancel", key=f"rename_cancel_{sid}", use_container_width=True):
                            st.session_state.rename_mode = None
                            st.rerun()
                else:
                    bc1, bc2, bc3 = st.columns(3)
                    with bc1:
                        if st.button(
                            "📂 Load",
                            key=f"load_sess_{sid}",
                            use_container_width=True,
                            disabled=is_current,
                        ):
                            msgs = get_messages(sid)
                            st.session_state.current_session_id = sid
                            st.session_state.chat_history = msgs
                            st.session_state.session_loaded = True
                            st.rerun()
                    with bc2:
                        if st.button(
                            "✏️ Rename",
                            key=f"rename_sess_{sid}",
                            use_container_width=True,
                        ):
                            st.session_state.rename_mode = sid
                            st.rerun()
                    with bc3:
                        if st.button(
                            "🗑️ Del",
                            key=f"del_sess_{sid}",
                            use_container_width=True,
                        ):
                            delete_session(sid)
                            # If deleted current session, create a new one
                            if is_current:
                                new_sid = create_session()
                                st.session_state.current_session_id = new_sid
                                st.session_state.chat_history = []
                            st.rerun()




# ─── Main Content ─────────────────────────────────────────────────────────────
def render_main():
    # ── Header ──
    col_title, col_status = st.columns([4, 1])
    with col_title:
        st.markdown("""
        <div>
            <span class="main-title">🧠 Multi Document RAG Chatbot </span>
            <div class="main-subtitle">Multi-Document RAG · LM Studio · ChromaDB · Local AI</div>
        </div>
        """, unsafe_allow_html=True)
    with col_status:
        st.markdown("<br>", unsafe_allow_html=True)
        try:
            col_stats = get_collection_stats()
            n = col_stats["total_vectors"]
            st.markdown(
                f'<div style="text-align:right;"><span class="badge-success">● {n:,} vectors</span></div>',
                unsafe_allow_html=True,
            )
        except Exception:
            pass

    st.markdown("<hr>", unsafe_allow_html=True)

    # ── Tabs ──
    tab_chat, tab_docs, tab_viewer = st.tabs(["💬 Chat", "📁 Documents", "📖 Viewer"])

    with tab_chat:
        render_chat_tab()

    with tab_docs:
        render_documents_tab()

    with tab_viewer:
        render_viewer_tab()


# ─── Chat Tab ─────────────────────────────────────────────────────────────────
def render_chat_tab():
    # ── Chat history display ──
    chat_container = st.container()
    with chat_container:
        if not st.session_state.chat_history:
            st.markdown("""
            <div style="text-align:center; padding:60px 20px; color:#6e7681;">
                <div style="font-size:3rem; margin-bottom:12px;">💬</div>
                <div style="font-size:1.1rem; font-weight:600; color:#8b949e;">Start a conversation</div>
                <div style="font-size:0.85rem; margin-top:8px;">
                    Upload documents using the sidebar, then ask questions below.
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            for msg in st.session_state.chat_history:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                sources = msg.get("sources", [])
                timestamp = msg.get("timestamp", "")

                if role == "user":
                    with st.chat_message("user", avatar="👤"):
                        st.markdown(content)
                        if timestamp:
                            st.markdown(
                                f'<div class="chat-timestamp">{timestamp}</div>',
                                unsafe_allow_html=True,
                            )
                else:
                    with st.chat_message("assistant", avatar="🧠"):
                        st.markdown(content)

                        # Source citations
                        if sources:
                            st.markdown("---")
                            st.markdown("**📚 Sources:**")
                            source_cols = st.columns(min(len(sources), 3))
                            for i, src in enumerate(sources):
                                col_idx = i % min(len(sources), 3)
                                with source_cols[col_idx]:
                                    fname = src.get("filename", "Unknown")
                                    pnum  = src.get("page_number", 1)
                                    ftype = src.get("doc_type", "")
                                    fpath = src.get("filepath", "")
                                    text  = src.get("text", "")
                                    emoji = doc_type_emoji(ftype)

                                    if st.button(
                                        f"{emoji} {fname}\n📄 Page {pnum}",
                                        key=f"src_{fname}_{pnum}_{i}_{id(msg)}",
                                        use_container_width=True,
                                    ):
                                        st.session_state.viewer_open    = True
                                        st.session_state.viewer_filename = fname
                                        st.session_state.viewer_filepath = fpath
                                        st.session_state.viewer_page    = pnum
                                        st.session_state.viewer_doc_type = ftype
                                        st.session_state.viewer_text    = text
                                        st.rerun()


                        if timestamp:
                            usage_str = ""
                            token_usage = msg.get("token_usage")
                            if token_usage:
                                p_tok = token_usage.get("prompt_tokens", 0)
                                c_tok = token_usage.get("completion_tokens", 0)
                                t_tok = token_usage.get("total_tokens", 0)
                                usage_str = f"  ·  🪙 {t_tok} tokens (prompt: {p_tok}, completion: {c_tok})"
                            st.markdown(
                                f'<div class="chat-timestamp">{timestamp}{usage_str}</div>',
                                unsafe_allow_html=True,
                            )

    # ── Document viewer inline (when source clicked) ──
    if st.session_state.viewer_open and st.session_state.viewer_filename:
        with st.expander(
            f"📖 {st.session_state.viewer_filename} — Page {st.session_state.viewer_page}",
            expanded=True,
        ):
            col_close, _ = st.columns([1, 5])
            with col_close:
                if st.button("✕ Close", key="btn_close_viewer_chat"):
                    st.session_state.viewer_open = False
                    st.session_state.viewer_text = ""
                    st.rerun()
            
            # Show matching text snippet at the top!
            matching_text = st.session_state.get("viewer_text", "")
            if matching_text:
                st.markdown("**🔍 Matching Text Snippet:**")
                st.info(matching_text)
                st.markdown("---")
            show_document_viewer_modal(
                filename=st.session_state.viewer_filename,
                filepath=st.session_state.viewer_filepath,
                page_number=st.session_state.viewer_page,
                doc_type=st.session_state.viewer_doc_type,
                caller="chat",
            )

    # ── Chat input ──
    st.markdown("<br>", unsafe_allow_html=True)
    user_input = st.chat_input(
        "Ask a question about your documents...",
        key="chat_input_main",
    )

    if user_input and user_input.strip():
        query = user_input.strip()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur_sid = st.session_state.current_session_id

        # Build user message
        user_msg = {
            "role":      "user",
            "content":   query,
            "sources":   [],
            "timestamp": timestamp,
        }
        st.session_state.chat_history.append(user_msg)
        # ── Auto-save user message to disk immediately ──
        if cur_sid:
            append_message(cur_sid, user_msg)

        # Generate answer
        with st.spinner("🤔 Thinking..."):
            history_for_llm = [
                {"role": m["role"], "content": m["content"]}
                for m in st.session_state.chat_history[:-1]
                if m["role"] in ("user", "assistant")
            ]
            answer, sources, _, token_usage = generate_answer(query, chat_history=history_for_llm)

        # Build assistant message
        asst_msg = {
            "role":      "assistant",
            "content":   answer,
            "sources":   sources,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "token_usage": token_usage,
        }
        st.session_state.chat_history.append(asst_msg)
        # ── Auto-save assistant message to disk immediately ──
        if cur_sid:
            append_message(cur_sid, asst_msg)

        st.rerun()



# ─── Documents Tab ────────────────────────────────────────────────────────────
def render_documents_tab():
    st.markdown("### 📁 Document Management")

    docs = get_all_documents()

    if not docs:
        st.markdown("""
        <div style="text-align:center; padding:40px; color:#6e7681;">
            <div style="font-size:2.5rem; margin-bottom:12px;">📂</div>
            <div style="font-size:1rem;">No documents ingested yet.</div>
            <div style="font-size:0.85rem; margin-top:6px;">Upload files using the sidebar.</div>
        </div>
        """, unsafe_allow_html=True)
        return

    # ── Search / Filter ──
    search = st.text_input("🔍 Search documents", placeholder="Filter by filename...", key="doc_search")

    filtered_docs = [
        d for d in docs
        if not search or search.lower() in d.get("filename", "").lower()
    ]

    st.markdown(f"<small style='color:#8b949e;'>Showing {len(filtered_docs)} of {len(docs)} documents</small>", unsafe_allow_html=True)

    st.markdown("---")

    for doc in filtered_docs:
        filename = doc.get("filename", "Unknown")
        file_hash = doc.get("file_hash", "")
        doc_type = doc.get("document_type", "unknown")
        total_chunks = doc.get("total_chunks", 0)
        total_pages = doc.get("total_pages", 0)
        upload_ts = doc.get("upload_timestamp", "")
        filepath = doc.get("filepath", "")

        try:
            dt = datetime.fromisoformat(upload_ts)
            upload_date = dt.strftime("%b %d, %Y %H:%M")
        except Exception:
            upload_date = upload_ts

        emoji = doc_type_emoji(doc_type)
        exists = os.path.exists(filepath) if filepath else False

        with st.container():
            st.markdown(f"""
            <div class="doc-row">
                <div class="doc-filename">{emoji} {filename}</div>
                <div class="doc-meta">
                    {doc_type.upper()} &nbsp;·&nbsp; 
                    {total_pages} page{'s' if total_pages != 1 else ''} &nbsp;·&nbsp; 
                    {total_chunks:,} chunks &nbsp;·&nbsp; 
                    📅 {upload_date}
                    {'&nbsp;·&nbsp; <span style="color:#3fb950;">✓ File exists</span>' if exists else '&nbsp;·&nbsp; <span style="color:#f85149;">✗ File missing</span>'}
                </div>
            </div>
            """, unsafe_allow_html=True)

            btn_col1, btn_col2, btn_col3, btn_col4 = st.columns([2, 2, 2, 4])

            with btn_col1:
                if st.button(
                    "👁️ View",
                    key=f"view_{file_hash}",
                    use_container_width=True,
                    disabled=not exists,
                ):
                    st.session_state.viewer_filename = filename
                    st.session_state.viewer_filepath = filepath
                    st.session_state.viewer_page = 1
                    st.session_state.viewer_doc_type = doc_type
                    st.session_state.viewer_open = True

            with btn_col2:
                if st.button(
                    "🔄 Re-index",
                    key=f"reindex_{file_hash}",
                    use_container_width=True,
                    disabled=not exists,
                ):
                    with st.spinner(f"Re-indexing {filename}..."):
                        try:
                            ok, msg, n = ingest_file(
                                filepath,
                                original_filename=filename,
                                force_reindex=True,
                            )
                            if ok:
                                st.success(msg)
                            else:
                                st.warning(msg)
                        except Exception as e:
                            st.error(f"Re-index failed: {e}")
                    st.rerun()

            with btn_col3:
                if st.button(
                    "🗑️ Delete",
                    key=f"delete_{file_hash}",
                    use_container_width=True,
                ):
                    with st.spinner(f"Deleting {filename}..."):
                        try:
                            # Remove from vector DB
                            deleted_vectors = delete_by_file_hash(file_hash)
                            # Remove from registry
                            unregister_document(file_hash)
                            # Optionally remove file from documents folder
                            if filepath and os.path.exists(filepath):
                                try:
                                    os.remove(filepath)
                                except OSError:
                                    pass
                            st.success(f"✅ Deleted '{filename}' ({deleted_vectors} vectors removed).")
                        except Exception as e:
                            st.error(f"Delete failed: {e}")
                    st.rerun()

        st.markdown("")  # Spacing


# ─── Viewer Tab ───────────────────────────────────────────────────────────────
def render_viewer_tab():
    st.markdown("### 📖 Document Viewer")

    docs = get_all_documents()
    if not docs:
        st.info("No documents available. Upload and ingest documents first.")
        return

    # ── Document selector ──
    doc_options = {
        f"{doc_type_emoji(d.get('document_type',''))} {d['filename']}": d
        for d in docs
    }
    selected_label = st.selectbox(
        "Select document",
        options=list(doc_options.keys()),
        key="viewer_doc_select",
    )
    selected_doc = doc_options.get(selected_label)

    if not selected_doc:
        return

    filepath = selected_doc.get("filepath", "")
    filename = selected_doc.get("filename", "")
    doc_type = selected_doc.get("document_type", "")
    total_pages = selected_doc.get("total_pages", 1)

    if not os.path.exists(filepath):
        st.error(f"❌ File not found at: `{filepath}`")
        st.info("The document may have been moved or deleted from disk.")
        return

    # ── Page selector ──
    col_page, col_btn = st.columns([3, 1])
    with col_page:
        if doc_type == "pdf":
            page_num = st.number_input(
                "Go to page",
                min_value=1,
                max_value=max(total_pages, 1),
                value=st.session_state.get("viewer_page", 1),
                step=1,
                key="viewer_page_input",
            )
        else:
            page_num = 1
            st.info(f"📄 Viewing: **{filename}**")

    with col_btn:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🔍 View", key="btn_viewer_go", use_container_width=True):
            st.session_state.viewer_page = page_num

    # ── Render document ──
    st.markdown("---")
    show_document_viewer_modal(
        filename=filename,
        filepath=filepath,
        page_number=st.session_state.get("viewer_page", 1),
        doc_type=doc_type,
        caller="viewer_tab",
    )


# ─── Run ──────────────────────────────────────────────────────────────────────
render_sidebar()
render_main()
