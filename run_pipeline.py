#!/usr/bin/env python3
"""
Run the wiki RAG pipeline: Step 1 (export JSON) then Step 2 (store in Chroma).
Step 3 (query/chat) is separate: use TestDatabase.py or ChatTest.py.
"""
import subprocess
import sys
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def run_step(script_name, description):
    path = os.path.join(SCRIPT_DIR, script_name)
    print(f"\n--- {description} ---")
    result = subprocess.run([sys.executable, path], cwd=SCRIPT_DIR)
    if result.returncode != 0:
        print(f"Pipeline failed at: {script_name}", file=sys.stderr)
        sys.exit(result.returncode)
    print(f"Done: {script_name}\n")

def main():
    print("Wiki RAG pipeline: Step 1 → Step 2")
    run_step("Test.py", "Step 1: Export wiki_articles → wiki_articles.json")
    run_step("store_chunks_in_chroma.py", "Step 2: Store chunks in ChromaDB")
    print("Pipeline complete. Use TestDatabase.py or ChatTest.py for Step 3 (query/chat).")

if __name__ == "__main__":
    main()
