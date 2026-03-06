# ◆ Real-Time RAG Assistant

> Project 6 of my RAG Mastery Journey

A production-grade RAG assistant with streaming responses,
live PDF ingestion, persistent conversation history, and
source highlighting. Upload any PDF and start asking
questions immediately — answers stream word by word.

---

## ✨ Four Production Upgrades

### 1. Streaming Responses
Words appear as they're generated — not after a 5-second wait.
Built with Groq's streaming API and Streamlit's `write_stream`.

### 2. Live PDF Ingestion
Upload any PDF mid-conversation. Indexed in seconds.
Progress bar shows extraction → chunking → embedding → storage.

### 3. Persistent Conversation History
Conversations saved to disk as JSON.
Reload the app tomorrow — your history is still there.
Sidebar shows all past conversations with auto-generated titles.

### 4. Source Highlighting
Every answer shows exactly which chunks were used.
Keywords highlighted in bold so users see why each
chunk was retrieved.

---

##  Architecture
```
ingest.py    → real-time PDF ingestion with progress callbacks
retrieval.py → semantic search + extractive highlighting
stream.py    → streaming generation via Groq
storage.py   → persistent JSON conversation history
app.py       → Streamlit UI tying everything together
```

---

##  Key Concepts Learned

| Concept | What it means |
|---|---|
| Streaming | `yield` chunks as generated, display immediately |
| Generator functions | `yield` vs `return` — lazy evaluation |
| `st.write_stream()` | Streamlit's streaming display API |
| Progress callbacks | Functions passed as parameters for UI updates |
| Extractive highlighting | Find relevant sentences, not whole chunks |
| JSON persistence | Conversations survive restarts |
| File-like objects | Handle both paths and uploaded files |

---

##  Setup & Run Locally

**1. Clone and install**
```bash
git clone https://github.com/YOUR_USERNAME/realtime-rag.git
cd realtime-rag
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**2. Environment variables**
```
GROQ_API_KEY=your-groq-key-here
```

**3. Run**
```bash
streamlit run app.py
```

Upload any PDF from the sidebar and start asking questions.

---

##  Project Structure
```
project6/
├── ingest.py     # Real-time PDF ingestion pipeline
├── retrieval.py  # Semantic search + source highlighting
├── stream.py     # Streaming generation with Groq
├── storage.py    # Persistent conversation history
├── app.py        # Streamlit production UI
├── requirements.txt
└── README.md
```

---

##  RAG Mastery Journey

| Project | Topic | Status |
|---|---|---|
| Project 1 | Document Analysis Using LLMs | ✅ Complete |
| Project 2 | RAG System From Scratch | ✅ Complete |
| Project 3 | Multi-Document RAG | ✅ Complete |
| Project 4 | GraphRAG Pipeline | ✅ Complete |
| Project 5 | Agentic RAG System | ✅ Complete |
| **Project 6** | **Real-Time RAG Assistant** | ✅ **Complete** |
| Project 7 | Production RAG API | 🔄 Next |

---

*Upload. Ask. Stream. Remember.*

LIVE LINK :
https://realtime-rag.streamlit.app/