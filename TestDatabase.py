import json
import sys
import chromadb
from langchain_ollama import OllamaEmbeddings

# ========== CONFIG (wiki articles in api_vector_db1) ==========
CHROMA_PATH = "api_vector_db1"
COLLECTION_NAME = "document_chunks"
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_EMBED_MODEL = "mxbai-embed-large:latest"
TOP_K = 10  # Number of chunks to return


def _content_from_doc(doc: str, main_section_name: str, sub_section_name: str) -> str:
    """Strip the stored header to get only content."""
    header = f"Main section: {main_section_name}\nSub section: {sub_section_name}\nContent:\n"
    if doc.startswith(header):
        return doc[len(header) :].strip()
    return doc


def retrieve_wiki_chunks(query: str, n_results: int = TOP_K):
    """Retrieve most relevant wiki article chunks from ChromaDB. Returns list of dicts in wiki format."""
    try:
        client = chromadb.PersistentClient(path=CHROMA_PATH)
        collection = client.get_collection(COLLECTION_NAME)

        model = OllamaEmbeddings(model=OLLAMA_EMBED_MODEL, base_url=OLLAMA_BASE_URL)
        query_embedding = model.embed_query(query)

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=["documents", "metadatas"],
        )

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]

        chunks = []
        for meta, doc in zip(metadatas, documents):
            main = meta.get("main_section_name", "")
            sub = meta.get("sub_section_name", "")
            content = _content_from_doc(doc, main, sub)
            chunks.append({
                "main_section_name": main,
                "sub_section_name": sub,
                "content": content,
            })
        return chunks
    except Exception as e:
        print(f"Error retrieving context: {e}")
        return []


def main():
    question = sys.argv[1] if len(sys.argv) >= 2 else "what is TMS System"
    chunks = retrieve_wiki_chunks(question, n_results=TOP_K)
    # Return data in wiki articles format (list of dicts), 10 chunks
    print(json.dumps(chunks, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
