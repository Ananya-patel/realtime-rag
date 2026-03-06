import streamlit as st
from pathlib import Path
from ingest import (
    ingest_pdf, get_indexed_documents, delete_document
)
from retrieval import (
    retrieve, build_context, highlight_keywords
)
from stream import stream_with_sources
from storage import ConversationStorage
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# Page config
# ============================================================

st.set_page_config(
    page_title="RAG Assistant",
    page_icon="◆",
    layout="wide"
)

# ============================================================
# Session state
# ============================================================

if "storage" not in st.session_state:
    st.session_state.storage = ConversationStorage()

if "current_conv_id" not in st.session_state:
    # Load most recent or create new
    convs = st.session_state.storage.list_conversations()
    if convs:
        st.session_state.storage.load_conversation(
            convs[0]["id"]
        )
        st.session_state.current_conv_id = convs[0]["id"]
    else:
        conv_id = st.session_state.storage.new_conversation()
        st.session_state.current_conv_id = conv_id

# ============================================================
# Sidebar
# ============================================================

with st.sidebar:
    st.title("◆ RAG Assistant")
    st.caption("Real-time · Streaming · Persistent")
    st.divider()

    # ---- New conversation ----
    if st.button("＋ New conversation", use_container_width=True):
        conv_id = st.session_state.storage.new_conversation()
        st.session_state.current_conv_id = conv_id
        st.rerun()

    # ---- Conversation history ----
    st.subheader("💬 History")
    convs = st.session_state.storage.list_conversations()

    if not convs:
        st.caption("No conversations yet")
    else:
        for conv in convs[:8]:  # show last 8
            n_msgs = len(conv["messages"])
            label = f"{conv['title']} ({n_msgs})"

            # Highlight current conversation
            is_current = (
                conv["id"] ==
                st.session_state.current_conv_id
            )
            if is_current:
                st.markdown(
                    f"**→ {label}**",
                    help=conv["id"]
                )
            else:
                if st.button(
                    label,
                    key=f"conv_{conv['id']}",
                    use_container_width=True
                ):
                    st.session_state.storage\
                        .load_conversation(conv["id"])
                    st.session_state.current_conv_id = (
                        conv["id"]
                    )
                    st.rerun()

    st.divider()

    # ---- Document library ----
    st.subheader("📄 Documents")

    docs = get_indexed_documents()
    if not docs:
        st.caption("No documents indexed yet")
    else:
        for doc in docs:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.caption(
                    f"● {doc['source']} "
                    f"({doc['chunks']} chunks)"
                )
            with col2:
                if st.button(
                    "✕",
                    key=f"del_{doc['doc_id']}",
                    help=f"Remove {doc['source']}"
                ):
                    delete_document(doc["doc_id"])
                    st.rerun()

    # ---- Upload new PDF ----
    st.subheader("➕ Add Document")
    uploaded = st.file_uploader(
        "Upload PDF",
        type="pdf",
        label_visibility="collapsed"
    )

    if uploaded:
        progress_bar = st.progress(0)
        status_text  = st.empty()

        def update_progress(pct, msg):
            progress_bar.progress(pct)
            status_text.caption(msg)

        result = ingest_pdf(
            uploaded,
            uploaded.name,
            update_progress
        )

        if result["success"]:
            if result["already_indexed"]:
                st.info(f"Already indexed: {uploaded.name}")
            else:
                st.success(
                    f"✅ {result['chunks']} chunks indexed"
                )
                st.rerun()
        else:
            st.error(f"Failed: {result.get('error')}")

    st.divider()

    # ---- Settings ----
    st.subheader("⚙️ Settings")
    top_k = st.slider("Chunks to retrieve", 2, 6, 3)
    show_sources = st.toggle("Show sources", value=True)
    show_highlights = st.toggle(
        "Show highlights", value=True
    )

    # Stats
    stats = st.session_state.storage.get_stats()
    st.caption(
        f"{stats['total_conversations']} conversations · "
        f"{stats['total_messages']} messages"
    )

# ============================================================
# Main chat area
# ============================================================

st.title("RAG Assistant")
st.caption(
    "Upload any PDF and ask questions. "
    "Answers stream in real time with highlighted sources."
)
st.divider()

# ---- Load and display messages ----
messages = st.session_state.storage.get_messages()

if not messages:
    st.markdown("""
    **Get started:**
    - Upload a PDF in the sidebar
    - Or ask about already-indexed documents
    - Answers stream word by word with sources shown
    """)

for msg in messages:
    if msg["role"] == "user":
        with st.chat_message("user"):
            st.write(msg["content"])

    else:
        with st.chat_message("assistant"):
            st.write(msg["content"])

            # Show sources
            if show_sources and msg.get("sources"):
                with st.expander(
                    f"📚 Sources "
                    f"({len(msg['sources'])} chunks)"
                ):
                    for i, chunk in enumerate(
                        msg["sources"]
                    ):
                        st.markdown(
                            f"**Source {i+1}** — "
                            f"`{chunk['source']}` "
                            f"page {chunk['page']} · "
                            f"relevance: "
                            f"{chunk['similarity']:.2f}"
                        )

                        # Show highlights
                        if (show_highlights and
                                chunk.get("highlights")):
                            for h in chunk["highlights"]:
                                highlighted = (
                                    highlight_keywords(
                                        h,
                                        msg["content"]
                                        if msg.get(
                                            "content"
                                        ) else ""
                                    )
                                )
                                st.markdown(
                                    f"> {highlighted}"
                                )

                        st.divider()

            if msg.get("steps"):
                st.caption(
                    f"Retrieved in "
                    f"{msg.get('steps', 0)} steps"
                )

# ============================================================
# Chat input
# ============================================================

query = st.chat_input(
    "Ask anything about your documents..."
)

if query:
    # Check if documents are indexed
    if not get_indexed_documents():
        st.warning(
            "No documents indexed yet. "
            "Upload a PDF in the sidebar first."
        )
        st.stop()

    # Show user message
    with st.chat_message("user"):
        st.write(query)

    # Save user message
    st.session_state.storage.add_message(
        "user", query
    )

    # ---- Retrieve ----
    with st.spinner("Searching documents..."):
        # Add conversation context to query
        context_str = (
            st.session_state.storage
            .get_recent_context(n_turns=3)
        )
        search_query = query
        if context_str:
            search_query = (
                f"{context_str}\n\nCurrent: {query}"
            )

        chunks = retrieve(
            query,        # use original for embedding
            top_k=top_k
        )

    if not chunks:
        with st.chat_message("assistant"):
            answer = (
                "I couldn't find relevant information "
                "in the indexed documents for that question."
            )
            st.write(answer)
        st.session_state.storage.add_message(
            "assistant", answer
        )
        st.rerun()

    # ---- Stream response ----
    with st.chat_message("assistant"):
        # Build context from chunks
        context = build_context(chunks)

        # Stream the answer — words appear as generated
        answer = st.write_stream(
            stream_with_sources(query, chunks)
        )

        # Show sources immediately after answer
        if show_sources and chunks:
            with st.expander(
                f"📚 Sources ({len(chunks)} chunks)"
            ):
                for i, chunk in enumerate(chunks):
                    st.markdown(
                        f"**Source {i+1}** — "
                        f"`{chunk['source']}` "
                        f"page {chunk['page']} · "
                        f"relevance: "
                        f"{chunk['similarity']:.2f}"
                    )

                    if (show_highlights and
                            chunk.get("highlights")):
                        for h in chunk["highlights"]:
                            highlighted = (
                                highlight_keywords(h, query)
                            )
                            st.markdown(
                                f"> {highlighted}"
                            )

                    st.divider()

    # ---- Save assistant message ----
    st.session_state.storage.add_message(
        role="assistant",
        content=answer,
        sources=chunks,
        steps=len(chunks)
    )

    st.rerun()