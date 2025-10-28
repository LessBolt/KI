"""
BUILD VECTOR STORE
==================

Tager chunks fra JSON og genererer vector store.

Input:  output/chunks.json
Output: output/chroma_db/
"""

import json
from pathlib import Path
from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings
from tqdm import tqdm


def build_vector_store():
    """
    Generer vector store fra chunks
    """
    
    print("="*70)
    print("BUILD VECTOR STORE")
    print("="*70)
    
    # Paths
    chunks_file = Path("output") / "chunks.json"
    vector_store_path = Path("output") / "chroma_db"
    
    # 1. Load chunks
    print("\n[1/4] Loading chunks...")
    with open(chunks_file, 'r', encoding='utf-8') as f:
        chunks = json.load(f)
    print(f"✅ Loaded {len(chunks)} chunks")
    
    # 2. Initialize embedding model
    print("\n[2/4] Loading embedding model...")
    model_name = "intfloat/multilingual-e5-large"
    print(f"Model: {model_name}")
    print("(First time will download ~2GB model - takes 2-3 min)")
    
    model = SentenceTransformer(model_name)
    print(f"✅ Model loaded (dim: {model.get_sentence_embedding_dimension()})")
    
    # 3. Generate embeddings
    print("\n[3/4] Generating embeddings...")
    
    # Prepare texts (med E5 instruction prefix)
    texts = [f"passage: {chunk['text']}" for chunk in chunks]
    
    # Batch encode (faster)
    embeddings = model.encode(
        texts,
        show_progress_bar=True,
        batch_size=8,
        convert_to_numpy=True
    )
    
    print(f"✅ Generated {len(embeddings)} embeddings")
    
    # 4. Store in Chroma
    print("\n[4/4] Storing in vector database...")
    
    # Initialize Chroma
    client = chromadb.PersistentClient(
        path=str(vector_store_path),
        settings=Settings(anonymized_telemetry=False)
    )
    
    # Delete existing collection if exists
    try:
        client.delete_collection("databeskyttelsesloven")
        print("🗑️  Deleted old collection")
    except:
        pass
    
    # Create new collection
    collection = client.create_collection(
        name="databeskyttelsesloven",
        metadata={"description": "Danish Data Protection Act chunks"}
    )
    
    # Add chunks with embeddings
    collection.add(
        embeddings=embeddings.tolist(),
        documents=[chunk['text'] for chunk in chunks],
        metadatas=[{
            'chunk_id': chunk['chunk_id'],
            'paragraf': chunk['paragraf'],
            'afsnit': chunk['afsnit'],
            'afsnit_title': chunk['afsnit_title'],
            'kapitel': chunk['kapitel'],
            'kapitel_title': chunk['kapitel_title'],
            'token_count': chunk['token_count']
        } for chunk in chunks],
        ids=[chunk['chunk_id'] for chunk in chunks]
    )
    
    print(f"✅ Stored {collection.count()} chunks in vector database")
    
    # 5. Verify
    print("\n[VERIFY] Testing retrieval...")
    test_query = "Hvem kan klage til tilsynsmyndigheden?"
    query_embedding = model.encode(
        f"query: {test_query}",
        convert_to_numpy=True
    ).tolist()
    
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=1
    )
    
    top_result = results['metadatas'][0][0]
    print(f"✅ Test query OK - Top result: § {top_result['paragraf']}")
    
    print("\n" + "="*70)
    print("SUCCESS! Vector store ready.")
    print("="*70)
    print(f"Location: {vector_store_path}")
    print(f"Chunks: {len(chunks)}")
    print(f"Embedding dim: {model.get_sentence_embedding_dimension()}")
    print(f"\nNext: python demo.py")


if __name__ == "__main__":
    build_vector_store()

