"""
CreditCamp — Knowledge Base Indexing Script (FAISS version)
============================================================
Run this script ONCE to build the FAISS vector index from
your knowledge base markdown files.

Run again whenever you update/add knowledge files.

Usage:
    python scripts/index_knowledge.py

Run from your Django project root (where manage.py is).
"""

import os
import sys
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    print("❌ Error: GEMINI_API_KEY not found in your .env file.")
    sys.exit(1)

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR        = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR   = BASE_DIR / "knowledge_base"
INDEX_DIR       = BASE_DIR / "faiss_index"
INDEX_FILE      = INDEX_DIR / "index.faiss"
METADATA_FILE   = INDEX_DIR / "metadata.json"

# ── Imports ───────────────────────────────────────────────────────────────────
try:
    import faiss
    import numpy as np
    from google import genai
except ImportError as e:
    print(f"❌ Missing library: {e}")
    print("Run: pip install faiss-cpu google-generativeai numpy python-dotenv")
    sys.exit(1)


def load_knowledge_files(knowledge_dir: Path) -> list[dict]:
    """Load all markdown files from the knowledge base directory."""
    documents = []
    md_files = sorted(knowledge_dir.glob("*.md"))

    if not md_files:
        print(f"❌ No .md files found in {knowledge_dir}")
        sys.exit(1)

    for filepath in md_files:
        print(f"  📄 Loading: {filepath.name}")
        content = filepath.read_text(encoding="utf-8")

        # Extract metadata from YAML frontmatter
        url = "/"
        page_name = filepath.stem
        for line in content.splitlines():
            if line.startswith("url:"):
                url = line.split("url:")[-1].strip()
            if line.startswith("page:"):
                page_name = line.split("page:")[-1].strip()

        documents.append({
            "content":  content,
            "source":   page_name,
            "url":      url,
            "filename": filepath.name,
        })

    return documents


def chunk_documents(documents: list[dict]) -> list[dict]:
    """Split documents into smaller chunks for better retrieval."""
    all_chunks = []

    for doc in documents:
        lines      = doc["content"].splitlines()
        chunks     = []
        current    = []
        chunk_size = 300  # characters to modify during the FAISS AI work

        for line in lines:
            current.append(line)
            current_text = "\n".join(current)

            # Start a new chunk at headings or when size exceeded
            if (line.startswith("##") and len(current_text) > 100) or \
               len(current_text) > chunk_size:
                chunk_text = "\n".join(current[:-1]).strip()
                if chunk_text:
                    chunks.append(chunk_text)
                current = [line]

        # Don't forget the last chunk
        if current:
            last = "\n".join(current).strip()
            if last:
                chunks.append(last)

        for chunk_text in chunks:
            all_chunks.append({
                "text":     chunk_text,
                "source":   doc["source"],
                "url":      doc["url"],
                "filename": doc["filename"],
            })

    return all_chunks


def embed_texts(texts: list[str], api_key: str) -> np.ndarray:
    """Embed a list of texts using Gemini's embedding model."""
    client = genai.Client(api_key=api_key)

    all_embeddings = []
    for i, text in enumerate(texts):
        print(f"  🔢 Embedding chunk {i + 1}/{len(texts)}...", end="\r")
        result = client.models.embed_content(
            model="gemini-embedding-001",
            contents=text,
        )
        all_embeddings.append(result.embeddings[0].values)

    print()  # newline after progress
    return np.array(all_embeddings, dtype="float32")


def build_index(chunks: list[dict], api_key: str, index_dir: Path):
    """Embed chunks and store in a FAISS index."""
    texts = [c["text"] for c in chunks]

    # Embed all chunks
    vectors = embed_texts(texts, api_key)

    # Normalize for cosine similarity
    faiss.normalize_L2(vectors)

    # Build FAISS index
    dimension = vectors.shape[1]
    index = faiss.IndexFlatIP(dimension)  # Inner Product = cosine after normalization
    index.add(vectors)

    # Save index and metadata
    index_dir.mkdir(exist_ok=True)
    faiss.write_index(index, str(INDEX_FILE))

    metadata = [
        {
            "text":     c["text"],
            "source":   c["source"],
            "url":      c["url"],
            "filename": c["filename"],
        }
        for c in chunks
    ]
    METADATA_FILE.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    return len(chunks)


def main():
    print("\n🚀 CreditCamp — Knowledge Base Indexing (FAISS)")
    print("=" * 50)

    # 1. Load files
    print("\n📂 Loading knowledge files...")
    documents = load_knowledge_files(KNOWLEDGE_DIR)
    print(f"  ✅ Loaded {len(documents)} file(s)")

    # 2. Chunk
    print("\n✂️  Splitting into chunks...")
    chunks = chunk_documents(documents)
    print(f"  ✅ Created {len(chunks)} chunks")

    # 3. Build index
    print(f"\n🧠 Embedding & building index (may take 30–60 seconds)...")
    total = build_index(chunks, GEMINI_API_KEY, INDEX_DIR)

    print(f"\n✅ Done! {total} chunks saved to: {INDEX_DIR}/")
    print("   → index.faiss    (the vector index)")
    print("   → metadata.json  (the original text + page info)")
    print("\nYou can now start your Django server. The chatbot is ready.")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    main()
