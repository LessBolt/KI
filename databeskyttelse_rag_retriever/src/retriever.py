"""
RETRIEVER: Main funktion til opgaven
=====================================

Input:  Spørgsmål om informationssikkerhed
Output: Relevante chunks formateret til LLM
"""

from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any
from pathlib import Path


# CONFIGURATION
EMBEDDING_MODEL = "intfloat/multilingual-e5-large"
VECTOR_STORE_PATH = Path(__file__).parent.parent / "output" / "chroma_db"
COLLECTION_NAME = "databeskyttelsesloven"
DEFAULT_TOP_K = 3


def retrieve_chunks(
    query: str,
    top_k: int = DEFAULT_TOP_K,
    format: str = 'llm'
) -> str:
    """
    HOVEDFUNKTION: Retriever chunks til RAG
    
    Args:
        query: Bruger spørgsmål (e.g., "Hvem kan klage til tilsynsmyndigheden?")
        top_k: Antal chunks at returnere (default: 3)
        format: Output format - 'llm' (LLM-ready) eller 'plain' (human-readable)
    
    Returns:
        Formateret string med relevante chunks klar til LLM
    
    Eksempel:
        >>> result = retrieve_chunks("Hvad siger loven om tv-overvågning?")
        >>> print(result)
        KONTEKST FRA DATABESKYTTELSESLOVEN:
        
        [CHUNK 1 - § 2]
        ...
    """
    
    # 1. Load embedding model
    model = SentenceTransformer(EMBEDDING_MODEL)
    
    # 2. Encode query (med E5 instruction prefix)
    query_with_prefix = f"query: {query}"
    query_embedding = model.encode(query_with_prefix, convert_to_numpy=True).tolist()
    
    # 3. Search vector store
    client = chromadb.PersistentClient(
        path=str(VECTOR_STORE_PATH),
        settings=Settings(anonymized_telemetry=False)
    )
    collection = client.get_collection(name=COLLECTION_NAME)
    
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )
    
    # 4. Format output
    if format == 'llm':
        return _format_llm(query, results)
    else:
        return _format_plain(query, results)


def _format_llm(query: str, results: Dict[str, Any]) -> str:
    """Format chunks for LLM input (RAG-ready)"""
    
    chunks_formatted = []
    
    for i, (doc_id, text, metadata) in enumerate(zip(
        results['ids'][0],
        results['documents'][0],
        results['metadatas'][0]
    ), 1):
        
        chunk_text = f"""[CHUNK {i} - § {metadata['paragraf']}]
Afsnit {metadata['afsnit']}: {metadata['afsnit_title']}
Kapitel {metadata['kapitel']}: {metadata['kapitel_title']}

{text}"""
        
        chunks_formatted.append(chunk_text)
    
    # Full LLM-ready format
    output = f"""KONTEKST FRA DATABESKYTTELSESLOVEN:

{chr(10).join(['───' * 23 + chr(10) + chunk + chr(10) for chunk in chunks_formatted])}
───────────────────────────────────────────────────────────────────

Besvar følgende spørgsmål UDELUKKENDE baseret på konteksten ovenfor.
Hvis svaret ikke findes i konteksten, sig "Informationen findes ikke i de givne kilder."

SPØRGSMÅL: {query}
"""
    
    return output


def _format_plain(query: str, results: Dict[str, Any]) -> str:
    """Format chunks for human reading"""
    
    output = [
        "="*70,
        "RETRIEVAL RESULTAT",
        "="*70,
        f'Query: "{query}"',
        f"Top-{len(results['ids'][0])} chunks:\n"
    ]
    
    for i, (doc_id, text, metadata, distance) in enumerate(zip(
        results['ids'][0],
        results['documents'][0],
        results['metadatas'][0],
        results['distances'][0]
    ), 1):
        
        similarity = 1.0 / (1.0 + distance)
        
        output.append("-"*70)
        output.append(f"CHUNK {i} | § {metadata['paragraf']} | Score: {similarity:.3f}")
        output.append("-"*70)
        output.append(f"Afsnit {metadata['afsnit']}: {metadata['afsnit_title']}")
        output.append(f"Kapitel {metadata['kapitel']}: {metadata['kapitel_title']}")
        output.append("")
        output.append(text)
        output.append("")
    
    output.append("="*70)
    
    return "\n".join(output)


# Quick test
if __name__ == "__main__":
    # Test query
    result = retrieve_chunks(
        query="Hvem kan klage til tilsynsmyndigheden?",
        top_k=3,
        format='plain'
    )
    
    print(result)

