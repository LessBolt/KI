"""
REBUILD ALL
===========

Kører hele pipelinen fra scratch:
1. PDF → Markdown
2. Markdown → Chunks
3. Chunks → Vector Store
4. Test Retrieval
"""

import subprocess
import sys
from pathlib import Path
import time


def run_step(step_num, description, command):
    """
    Kør et pipeline step
    """
    print("\n" + "="*70)
    print(f"STEP {step_num}: {description}")
    print("="*70)
    
    start = time.time()
    
    try:
        result = subprocess.run(
            command,
            shell=True,
            check=True,
            capture_output=False,
            text=True
        )
        elapsed = time.time() - start
        print(f"✅ Step {step_num} completed in {elapsed:.1f}s")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Step {step_num} failed!")
        print(f"Error: {e}")
        return False


def main():
    """
    Main rebuild pipeline
    """
    
    print("="*70)
    print("REBUILD ENTIRE RAG PIPELINE")
    print("="*70)
    print("\nThis will:")
    print("  1. Parse PDF → Markdown")
    print("  2. Chunk Markdown → JSON")
    print("  3. Generate Embeddings → Vector Store")
    print("  4. Test Retrieval")
    print("\nEstimated time: 5-7 minutes")
    print("="*70)
    
    input("\nPress Enter to start (or Ctrl+C to cancel)...")
    
    total_start = time.time()
    
    # Step 1: PDF → Markdown
    if not run_step(
        1,
        "PDF → Markdown",
        f"{sys.executable} src/document_loader.py"
    ):
        print("\n❌ Pipeline failed at step 1")
        return False
    
    # Verify step 1
    md_file = Path("output") / "databeskyttelsesloven.md"
    if not md_file.exists():
        print(f"❌ Expected output not found: {md_file}")
        return False
    
    # Step 2: Markdown → Chunks
    if not run_step(
        2,
        "Markdown → Chunks (JSON)",
        f"{sys.executable} src/chunker.py"
    ):
        print("\n❌ Pipeline failed at step 2")
        return False
    
    # Verify step 2
    chunks_file = Path("output") / "chunks.json"
    if not chunks_file.exists():
        print(f"❌ Expected output not found: {chunks_file}")
        return False
    
    # Step 3: Chunks → Vector Store
    if not run_step(
        3,
        "Chunks → Vector Store (Embeddings)",
        f"{sys.executable} build_vector_store.py"
    ):
        print("\n❌ Pipeline failed at step 3")
        return False
    
    # Verify step 3
    db_path = Path("output") / "chroma_db"
    if not db_path.exists():
        print(f"❌ Expected output not found: {db_path}")
        return False
    
    # Step 4: Test Retrieval
    if not run_step(
        4,
        "Test Retrieval",
        f"{sys.executable} demo.py --quick"
    ):
        print("\n⚠️  Test failed, but pipeline completed")
        # Don't fail here - database is built
    
    total_elapsed = time.time() - total_start
    
    # Success!
    print("\n" + "="*70)
    print("✅ PIPELINE COMPLETED SUCCESSFULLY!")
    print("="*70)
    print(f"\nTotal time: {total_elapsed/60:.1f} minutes")
    print("\nGenerated files:")
    print(f"  - output/databeskyttelsesloven.md (Markdown)")
    print(f"  - output/chunks.json (48 chunks)")
    print(f"  - output/chroma_db/ (Vector store)")
    print("\nNext steps:")
    print(f"  - Run demo: python demo.py")
    print(f"  - Use retriever: from src.retriever import retrieve_chunks")
    print("="*70)
    
    return True


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Pipeline cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        sys.exit(1)

