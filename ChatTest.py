#!/usr/bin/env python3
"""
RAG (Retrieval-Augmented Generation) Chat for Wiki Articles (QC Portal)
- Retrieves relevant wiki article chunks from ChromaDB (main_section, sub_section, content)
- Sends context + query to Ollama
- Gradio web interface
"""

import chromadb
from langchain_ollama import OllamaEmbeddings
import requests
import gradio as gr
import re

# ========== CONFIG (wiki_articles.json → document_chunks in api_vector_db1) ==========
CHROMA_PATH = "api_vector_db1"
COLLECTION_NAME = "document_chunks"
OLLAMA_MODEL = "llama3.2"
OLLAMA_EMBED_MODEL = "mxbai-embed-large:latest"
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_URL = f"{OLLAMA_BASE_URL}/api/generate"
TOP_K = 10
MAX_OUTPUT_TOKENS = 3000
# ============================

# ---- WIKI RETRIEVAL ----
def _content_from_doc(doc: str, main_section_name: str, sub_section_name: str) -> str:
    """Strip the stored header to get only content."""
    header = f"Main section: {main_section_name}\nSub section: {sub_section_name}\nContent:\n"
    if doc.startswith(header):
        return doc[len(header) :].strip()
    return doc


def _strip_html(html: str) -> str:
    """Remove HTML tags for cleaner context to the LLM, but keep link URLs."""
    if not html:
        return ""

    # First, replace <a ... href="URL" ...>...</a> with the URL itself
    def _anchor_to_url(match: "re.Match") -> str:
        tag = match.group(0)
        href_match = re.search(r'href=["\\\'](.*?)["\\\']', tag, flags=re.IGNORECASE)
        if href_match:
            return " " + href_match.group(1) + " "
        return " "

    text = re.sub(r"<a\b[^>]*>.*?</a>", _anchor_to_url, html, flags=re.IGNORECASE | re.DOTALL)

    # Remove all remaining HTML tags
    text = re.sub(r"<[^>]+>", " ", text)
    # Normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


def retrieve_context(query):
    """Retrieve most relevant wiki article chunks from ChromaDB (wiki_articles format)."""
    try:
        client = chromadb.PersistentClient(path=CHROMA_PATH)
        collection = client.get_collection(COLLECTION_NAME)

        embed_model = OllamaEmbeddings(model=OLLAMA_EMBED_MODEL, base_url=OLLAMA_BASE_URL)
        query_embedding = embed_model.embed_query(query)

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=TOP_K,
            include=["documents", "metadatas"],
        )

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]

        context_parts = []
        for meta, doc in zip(metadatas, documents):
            main = meta.get("main_section_name", "")
            sub = meta.get("sub_section_name", "")
            content = _content_from_doc(doc, main, sub)
            content_clean = _strip_html(content)
            context_parts.append(
                f"### Main section: {main}\n### Sub section: {sub}\n{content_clean}"
            )
        context = "\n\n---\n\n".join(context_parts)
        return context.strip()

    except Exception as e:
        return f"Error retrieving context: {e}"

# ---- OLLAMA CALL ----
def generate_with_ollama(prompt):
    """Send the query + context to Ollama model"""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "num_predict": MAX_OUTPUT_TOKENS,
                    "temperature": 0.2,
                },
            },
            timeout=600,
        )
        response.raise_for_status()
        data = response.json()

        if isinstance(data, dict) and "response" in data:
            return data["response"]
        elif isinstance(data, list):
            return "".join(chunk.get("response", "") for chunk in data)
        else:
            return str(data)

    except Exception as e:
        return f"Error calling Ollama: {e}"

# ---- MAIN RAG FUNCTION ----
def rag_chat(query):
    """Combine retrieval + generation for wiki articles."""
    context = retrieve_context(query)

    if not context:
        return "No relevant wiki articles found. Try rephrasing or asking about processes, audit, or change management."

    prompt = f"""You are a helpful assistant that answers questions using the QC Portal wiki articles (processes, audit, change management, etc.).

Rules:
- Use ONLY the provided context from the wiki articles to answer. Do not invent or assume information.
- The context is organized by Main section and Sub section. Cite which section your answer comes from when relevant.
- If the question is about a specific process (e.g. Change Management, Software Development, Audit): summarize the objective, scope, references, and responsibilities from the context.
- If the user asks for steps, guidelines, or responsibilities: list them clearly from the context.
- If the context does not contain enough information to answer, say so and suggest what kind of question might be answered with the available content.
- Keep answers clear and structured. Use bullet points or short paragraphs when helpful.
- Do not include raw HTML in your answer; use plain text only.

------------------
Context (from wiki_articles):
{context}
-------------------

Question: {query}

Answer based only on the context above:
"""

    answer = generate_with_ollama(prompt)
    return answer

# ---- GRADIO INTERFACE ----
iface = gr.Interface(
    fn=rag_chat,
    inputs=gr.Textbox(lines=2, placeholder="Ask about processes, audit, change management, software development..."),
    outputs=gr.Textbox(lines=20),
    title="QC Portal Wiki RAG Chat",
    description="Ask questions about wiki articles (processes, audit, change management). Answers are based on retrieved chunks from ChromaDB + Ollama."
)

if __name__ == "__main__":
    iface.launch()
