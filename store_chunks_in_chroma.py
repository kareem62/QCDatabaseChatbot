import json
import sys
import uuid
import chromadb
from langchain_ollama import OllamaEmbeddings
import os

# Parameters
CHROMA_PATH = "api_vector_db1"
COLLECTION_NAME = "document_chunks"
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "mxbai-embed-large:latest"
WIKI_ARTICLES_JSON = "wiki_articles.json"  # default input in same folder as script
# Embedding models have context limits; split content to stay under ~512 tokens
MAX_CHARS_PER_CHUNK = 1000

def setup_chroma_collection(collection_name=COLLECTION_NAME):
    """Setup ChromaDB collection"""
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    try:
        collection = client.get_collection(collection_name)
        print(f"Using existing collection: {collection_name}")
    except:
        collection = client.create_collection(
            name=collection_name,
            metadata={"description": "Wiki article chunks: main_section_name, sub_section_name, content"}
        )
        print(f"Created new collection: {collection_name}")
    return client, collection

def load_embedding_model():
    """Load Ollama embedding model via LangChain"""
    print("Loading Ollama embedding model...")
    model = OllamaEmbeddings(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL)
    print("✓ Ollama embedding model loaded successfully")
    return model

def store_chunks(input_file=None):
    if input_file is None:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        input_file = os.path.join(script_dir, WIKI_ARTICLES_JSON)
    if not os.path.exists(input_file):
        print(f"Error: File {input_file} not found.")
        return

    client, collection = setup_chroma_collection()
    model = load_embedding_model()

    print(f"Reading from {input_file}...")
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            articles = json.load(f)
    except Exception as e:
        print(f"Error reading JSON file: {e}")
        return

    documents = []
    metadatas = []
    ids = []

    # Split long content into sub-chunks to stay under embedding model context limit
    header_template = "Main section: {main}\nSub section: {sub}\nContent:\n"
    chunk_idx = 0
    for i, article in enumerate(articles):
        main_section_name = article.get('main_section_name', '')
        sub_section_name = article.get('sub_section_name', '')
        content = article.get('content', '') or ''
        header = header_template.format(main=main_section_name, sub=sub_section_name)
        max_content_len = MAX_CHARS_PER_CHUNK - len(header)

        if max_content_len <= 0:
            max_content_len = 1000

        start = 0
        sub_index = 0
        while start < len(content):
            piece = content[start : start + max_content_len]
            start += max_content_len
            text_to_embed = header + piece
            documents.append(text_to_embed)
            metadatas.append({
                "main_section_name": main_section_name,
                "sub_section_name": sub_section_name,
                "source_file": os.path.basename(input_file),
                "article_index": i,
                "chunk_index": chunk_idx,
                "sub_index": sub_index,
            })
            ids.append(f"wiki_{i}_{sub_index}_{uuid.uuid4().hex[:8]}")
            chunk_idx += 1
            sub_index += 1

    print(f"Processing {len(articles)} articles -> {len(documents)} embedding chunks...")

    if not documents:
        print("No documents to store.")
        return

    print("Generating embeddings...")
    embeddings = model.embed_documents(documents)

    print(f"Storing {len(documents)} chunks in ChromaDB...")
    collection.add(
        documents=documents,
        metadatas=metadatas,
        ids=ids,
        embeddings=embeddings
    )
    print("✓ Success! Chunks stored.")
    print(f"Collection count: {collection.count()}")

if __name__ == "__main__":
    input_path = sys.argv[1] if len(sys.argv) >= 2 else None
    store_chunks(input_path)
