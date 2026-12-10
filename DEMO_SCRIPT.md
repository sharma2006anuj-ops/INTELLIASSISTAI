# 5–7 minute demonstration script

## English introduction (mandatory)
“Hello, my name is Anuj Sharma. I am pursuing MCA in Artificial Intelligence and Machine Learning at Lovely Professional University. I am currently in my first semester. I completed my internship with LaunchED in the Artificial Intelligence domain. Today I am presenting IntelliAssist AI, a smart document assistant that helps users search, understand and verify information across PDFs, Word documents and text files.”

## Walkthrough
**Problem (30 sec):** Important information is scattered across long documents. Manual search takes time, and an answer without evidence is difficult to trust.

**Architecture (45 sec):** Explain upload, extraction, chunking, embeddings, retrieval, answer synthesis and citation.

**Live demo (2–3 min):**
1. Upload a readable PDF and click Process documents.
2. Ask “Summarise this document.”
3. Ask a specific factual question and open Evidence used.
4. Ask an unrelated question to demonstrate safe abstention.
5. Open Document insights and show summary, sentiment/intent signals and inventory.
6. Download conversation history.

**Technical differentiators (45 sec):** Explain MiniLM semantic embeddings, TF-IDF fallback, cosine similarity and source citations.

**Challenges and solutions (45 sec):** File formats handled with dedicated parsers; low-memory laptop supported with lightweight fallback; hallucination risk reduced through evidence-first answers and abstention.

**Closing (20 sec):** “The key contribution is not only answering questions, but showing exactly which document passage supports the answer.”
