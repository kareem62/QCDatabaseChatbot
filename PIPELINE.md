# Wiki Articles RAG Pipeline – Steps and What to Change

This project runs as a **3-step pipeline**. Use this file to see the order of steps and what to change when you modify the pipeline.

---

## Pipeline Overview

```
Step 1: Export from DB     Step 2: Index in Chroma     Step 3: Query / Chat
┌─────────────────────┐   ┌──────────────────────┐   ┌─────────────────────┐
│ Test.py              │   │ store_chunks_in_      │   │ TestDatabase.py     │
│ SQL Server           │──▶│ chroma.py            │──▶│ ChatTest.py         │
│ → wiki_articles.json │   │ wiki_articles.json   │   │ Query + Gradio chat │
└─────────────────────┘   │ → ChromaDB            │   └─────────────────────┘
                           └──────────────────────┘
```

---

## Step 1: Export wiki articles to JSON

**File:** `Test.py`

**What it does:**
- Connects to SQL Server (QC_Portal).
- Reads `wiki_articles` joined with `wiki_main_sections` and `wiki_sub_sections`.
- Writes one JSON object per row: `main_section_name`, `sub_section_name`, `content`.
- Saves to **`wiki_articles.json`** in the same folder as the script.

**What to change:**
| Item | Where | Purpose |
|------|--------|--------|
| DB connection | `server`, `database`, `username`, `password`, `connection_string` | Point to your SQL Server and DB. |
| Output path | `json_path = os.path.join(script_dir, "wiki_articles.json")` | Change filename or folder. |
| Query / columns | `cursor.execute(...)` and selected columns | Change tables or fields. |

**Run:**
```bash
python Test.py
```

---

## Step 2: Store chunks in ChromaDB

**File:** `store_chunks_in_chroma.py`

**What it does:**
- Reads **`wiki_articles.json`** (or a path you pass).
- Splits long content into sub-chunks so each stays under the embedding model limit.
- Embeds with **Ollama** (`mxbai-embed-large`) and stores in **ChromaDB** (collection `document_chunks`).

**What to change:**
| Item | Where | Purpose |
|------|--------|--------|
| Chroma path | `CHROMA_PATH = "api_vector_db1"` | Use another DB folder. |
| Collection name | `COLLECTION_NAME = "document_chunks"` | Use another collection. |
| Embedding model | `OLLAMA_MODEL = "mxbai-embed-large:latest"` | Use another Ollama embed model. |
| Input file | `WIKI_ARTICLES_JSON = "wiki_articles.json"` or CLI arg | Use another JSON file. |
| Chunk size | `MAX_CHARS_PER_CHUNK = 1000` | Tune chunk length. |

**Run:**
```bash
python store_chunks_in_chroma.py
# Or with custom file:
python store_chunks_in_chroma.py path/to/articles.json
```

---

## Step 3: Query and chat

**Files:** `TestDatabase.py` (CLI), `ChatTest.py` (Gradio UI)

**What they do:**
- Embed the user question with the **same** Ollama embedding model.
- Query ChromaDB for the top-k chunks (e.g. 10).
- Return chunks in wiki format: `main_section_name`, `sub_section_name`, `content`.
- **ChatTest.py** also builds a prompt and calls Ollama to generate an answer (RAG chat).

**What to change:**
| Item | Where | Purpose |
|------|--------|--------|
| Chroma path | `CHROMA_PATH = "api_vector_db1"` | Must match Step 2. |
| Collection name | `COLLECTION_NAME = "document_chunks"` | Must match Step 2. |
| Embedding model | `OLLAMA_EMBED_MODEL = "mxbai-embed-large:latest"` | Must match Step 2. |
| Number of chunks | `TOP_K = 10` | How many chunks to retrieve. |
| LLM for chat | `OLLAMA_MODEL = "llama3.2"` in ChatTest.py | Model used for final answer. |

**Run:**
```bash
# CLI: get 10 chunks as JSON for a question
python TestDatabase.py "your question"

# Gradio chat
python ChatTest.py
```

---

## Changing the pipeline (checklist)

1. **New database or schema**  
   Update **Test.py**: connection string and SQL query. Keep output format: `main_section_name`, `sub_section_name`, `content`.

2. **New JSON path or name**  
   Update **Test.py** output path and **store_chunks_in_chroma.py** input (default file or CLI).

3. **New vector DB or collection**  
   Set the same `CHROMA_PATH` and `COLLECTION_NAME` in:
   - `store_chunks_in_chroma.py`
   - `TestDatabase.py`
   - `ChatTest.py`

4. **New embedding model**  
   Set the same `OLLAMA_EMBED_MODEL` (or equivalent) in:
   - `store_chunks_in_chroma.py`
   - `TestDatabase.py`
   - `ChatTest.py`  
   Re-run **Step 2** after changing the model.

5. **Different chunk size or splitting**  
   Change `MAX_CHARS_PER_CHUNK` in **store_chunks_in_chroma.py**, then re-run Step 2.

6. **Different LLM for answers**  
   Change `OLLAMA_MODEL` only in **ChatTest.py**.

---

## Running the full pipeline (order)

1. **Export:** `python Test.py`  
   → Produces `wiki_articles.json`.

2. **Index:** `python store_chunks_in_chroma.py`  
   → Fills ChromaDB from `wiki_articles.json`.

3. **Use:**  
   - `python TestDatabase.py "question"` for retrieval only.  
   - `python ChatTest.py` for the chat UI.

Re-run Step 1 and Step 2 whenever the source DB or the JSON changes; Step 3 only reads from ChromaDB.
