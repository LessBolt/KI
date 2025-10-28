"""
DEMO: RAG Retriever til Databeskyttelsesloven
==============================================

Dette script demonstrerer retriever-funktionaliteten
med de 3 test-queries fra opgaven.
"""

from src.retriever import retrieve_chunks
from pathlib import Path


def run_demo():
    """
    Kør demo med de 3 spørgsmål fra opgaven
    """
    
    print("="*70)
    print("DEMO: RAG RETRIEVER - DATABESKYTTELSESLOVEN")
    print("="*70)
    print()
    
    # Test queries fra opgaven
    test_queries = [
        "Hvem kan klage til tilsynsmyndigheden?",
        "Hvilke betingelser skal være til stede før behandling af personoplysninger må finde sted?",
        "Hvornår skal databeskyttelsesforordningen ikke anvendes?"
    ]
    
    # Output fil
    output_file = Path("output") / "test_results.txt"
    output_file.parent.mkdir(exist_ok=True)
    
    results_text = []
    results_text.append("="*70)
    results_text.append("TEST RESULTATER: RAG RETRIEVER")
    results_text.append("="*70)
    results_text.append("")
    
    # Test hver query
    for i, query in enumerate(test_queries, 1):
        print(f"\n{'='*70}")
        print(f"TEST {i}/3")
        print(f"{'='*70}")
        print(f"Query: {query}")
        print(f"{'='*70}\n")
        
        # Retrieve chunks
        print("Retrieving...")
        result = retrieve_chunks(query, top_k=3, format='plain')
        
        # Print til terminal
        print(result)
        print("\n")
        
        # Gem til fil
        results_text.append(f"\n{'='*70}")
        results_text.append(f"TEST {i}: {query}")
        results_text.append(f"{'='*70}\n")
        results_text.append(result)
        results_text.append("")
        
        # Pause mellem queries
        if i < len(test_queries):
            input("Tryk Enter for næste test...")
    
    # Gem resultater
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("\n".join(results_text))
    
    print("\n" + "="*70)
    print("DEMO FÆRDIG!")
    print("="*70)
    print(f"\nResultater gemt til: {output_file}")
    print("\n💡 For at se LLM-ready format:")
    print('   result = retrieve_chunks(query, format="llm")')
    print()


def quick_test():
    """
    Quick test af én query
    """
    query = "Hvem kan klage til tilsynsmyndigheden?"
    
    print(f"\nQUICK TEST")
    print(f"Query: {query}\n")
    
    # Plain format
    print("--- PLAIN FORMAT ---")
    result_plain = retrieve_chunks(query, top_k=3, format='plain')
    print(result_plain)
    
    print("\n\n")
    
    # LLM format
    print("--- LLM-READY FORMAT ---")
    result_llm = retrieve_chunks(query, top_k=3, format='llm')
    print(result_llm)


if __name__ == "__main__":
    import sys
    
    if "--quick" in sys.argv:
        quick_test()
    else:
        run_demo()

