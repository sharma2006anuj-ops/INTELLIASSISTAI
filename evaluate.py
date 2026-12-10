from engine import DocumentEngine
from pathlib import Path

def run():
    e=DocumentEngine()
    sample=Path("sample_docs/sample_project_brief.txt")
    e.add_file(sample.name,sample.read_bytes())
    tests=[
        ("What are the required project deliverables?", "GitHub"),
        ("Which technologies are used for the interface?", "Streamlit"),
        ("What is the RAG workflow?", "embeddings"),
    ]
    print("INTELLIASSIST RETRIEVAL EVALUATION")
    print("Method:",e.method)
    passed=0
    for q,expected in tests:
        hits=e.retrieve(q,5)
        found=any(expected.lower() in h["text"].lower() for h,s in hits)
        passed+=found
        print(f"{'PASS' if found else 'CHECK'} | {q} | expected term={expected} | top-k={len(hits)}")
    print(f"Recall-style checks: {passed}/{len(tests)}")
if __name__=="__main__": run()
