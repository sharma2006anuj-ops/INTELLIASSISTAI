
import streamlit as st
import pandas as pd
import re
from collections import Counter
from storage import (
    save_document,
    load_documents,
    delete_all_documents
)
from engine import DocumentEngine, make_summary

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="IntelliAssist AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------------------------------
# DARK THEME - HIGH CONTRAST FIX
# --------------------------------------------------

st.markdown("""
<style>

/* Main application */
.stApp {
    background-color: #0B1120 !important;
    color: #F8FAFC !important;
}

/* Main content */
.main .block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* All text */
html, body, p, span, label, li,
div, h1, h2, h3, h4, h5, h6 {
    color: #F1F5F9;
}

/* Headings */
h1, h2, h3, h4 {
    color: #60A5FA !important;
    font-weight: 700 !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #111C30 !important;
    border-right: 1px solid #263852;
}

section[data-testid="stSidebar"] * {
    color: #F8FAFC !important;
}

/* Paragraphs and captions */
.stMarkdown p,
.stCaption,
small {
    color: #CBD5E1 !important;
}

/* Input fields */
.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    background-color: #1E293B !important;
    color: #FFFFFF !important;
    border: 1px solid #475569 !important;
    border-radius: 8px !important;
    caret-color: white !important;
}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder {
    color: #94A3B8 !important;
    opacity: 1 !important;
}

/* Select boxes */
.stSelectbox div[data-baseweb="select"] > div {
    background-color: #1E293B !important;
    color: white !important;
    border-color: #475569 !important;
}

/* Dropdown options */
div[data-baseweb="popover"],
div[data-baseweb="menu"] {
    background-color: #1E293B !important;
}

div[data-baseweb="menu"] * {
    color: white !important;
}

/* Buttons */
.stButton button,
.stDownloadButton button {
    background-color: #2563EB !important;
    color: #FFFFFF !important;
    border: 1px solid #3B82F6 !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1rem !important;
}

.stButton button p,
.stDownloadButton button p {
    color: #FFFFFF !important;
}

.stButton button:hover,
.stDownloadButton button:hover {
    background-color: #1D4ED8 !important;
    border-color: #60A5FA !important;
}

/* Tabs */
button[data-baseweb="tab"] {
    color: #CBD5E1 !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #60A5FA !important;
    border-bottom-color: #3B82F6 !important;
}

/* Cards */
div[data-testid="stMetric"] {
    background-color: #17243A !important;
    border: 1px solid #334155 !important;
    border-radius: 12px !important;
    padding: 16px !important;
}

div[data-testid="stMetric"] label {
    color: #CBD5E1 !important;
}

div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #60A5FA !important;
}

/* Chat messages */
div[data-testid="stChatMessage"] {
    background-color: #17243A !important;
    border: 1px solid #334155 !important;
    border-radius: 12px !important;
}

/* Expanders */
div[data-testid="stExpander"] {
    background-color: #17243A !important;
    border: 1px solid #334155 !important;
    border-radius: 10px !important;
}

div[data-testid="stExpander"] summary {
    color: #FFFFFF !important;
}

/* File uploader */
div[data-testid="stFileUploader"] {
    background-color: #17243A !important;
    border: 1px dashed #64748B !important;
    border-radius: 12px !important;
    padding: 12px !important;
}

div[data-testid="stFileUploader"] * {
    color: #F8FAFC !important;
}

/* Dataframes */
div[data-testid="stDataFrame"] {
    background-color: #17243A !important;
}

/* Alerts */
div[data-testid="stAlert"] {
    border-radius: 10px !important;
}

/* Horizontal lines */
hr {
    border-color: #334155 !important;
}

/* Links */
a {
    color: #60A5FA !important;
}

/* Checkboxes and radio buttons */
.stCheckbox label,
.stRadio label {
    color: #F1F5F9 !important;
}

/* Scrollbar */
::-webkit-scrollbar {
    width: 8px;
}

::-webkit-scrollbar-track {
    background: #0B1120;
}

::-webkit-scrollbar-thumb {
    background: #475569;
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "engine" not in st.session_state:
    st.session_state.engine = DocumentEngine()

if "messages" not in st.session_state:
    st.session_state.messages = []

if "processed_files" not in st.session_state:
    st.session_state.processed_files = set()

if "database_loaded" not in st.session_state:
    st.session_state.database_loaded = True

engine = st.session_state.engine


# --------------------------------------------------
# RESTORE SAVED DOCUMENTS
# --------------------------------------------------

if "documents_restored" not in st.session_state:

    try:
        saved_documents = load_documents()

        for filename, content in saved_documents:
            if filename not in st.session_state.processed_files:
                try:
                    engine.add_file(filename, content)
                    st.session_state.processed_files.add(filename)
                except Exception as error:
                    st.warning(f"Could not restore {filename}: {error}")

        st.session_state.documents_restored = True

    except Exception as error:
        st.error(f"Database loading error: {error}")


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown("# 🤖 IntelliAssist AI")
    st.caption("Your Intelligent Document Assistant")

    st.divider()

    st.markdown("### 📂 Upload Documents")

    uploaded_files = st.file_uploader(
        "Upload PDF, TXT or DOCX files",
        type=["pdf", "txt", "docx"],
        accept_multiple_files=True
    )

    if st.button("⚡ Process Documents", use_container_width=True):

        if uploaded_files:

            added = 0

            for file in uploaded_files:

                if file.name not in st.session_state.processed_files:

                    try:
                        file_content = file.getvalue()

                        engine.add_file(file.name, file_content)

                        save_document(file.name, file_content)

                        st.session_state.processed_files.add(file.name)

                        added += 1

                    except Exception as error:
                        st.error(f"Error processing {file.name}: {error}")

            if added:
                st.success(f"{added} document(s) processed successfully!")
            else:
                st.info("Documents are already processed.")

        else:
            st.warning("Please upload documents first.")

    st.divider()

    st.markdown("### 📊 Workspace")

    st.metric("Documents", len(engine.document_names()))

    st.metric("Knowledge Chunks", engine.chunk_count)

    st.caption(f"Search method: {engine.method}")

    st.divider()

    if st.button("🗑️ Clear Workspace", use_container_width=True):

        engine.clear()
        delete_all_documents()

        st.session_state.messages = []
        st.session_state.processed_files = set()

        st.rerun()

    st.caption("IntelliAssist AI Pro | Local Workspace")


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    "<h1>🤖 IntelliAssist AI Pro</h1>",
    unsafe_allow_html=True
)

st.markdown(
    "<p style='color:#CBD5E1;font-size:17px;'>"
    "An intelligent, evidence-based document analysis platform."
    "</p>",
    unsafe_allow_html=True
)

st.divider()


# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "💬 AI Assistant",
    "📊 Analytics",
    "📁 Document Explorer",
    "🔍 Document Comparison",
    "⚙️ System Information"
])


# --------------------------------------------------
# TAB 1 - AI ASSISTANT
# --------------------------------------------------

with tab1:

    st.subheader("Ask IntelliAssist")

    st.caption(
        "Ask questions based on your uploaded documents. "
        "Answers are supported by retrieved document evidence."
    )

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if question := st.chat_input("Ask something about your documents..."):

        if not engine.document_names():

            st.warning("Upload and process documents first.")

        else:

            st.session_state.messages.append({
                "role": "user",
                "content": question
            })

            with st.chat_message("user"):
                st.markdown(question)

            with st.chat_message("assistant"):

                with st.spinner("Searching your knowledge base..."):

                    try:
                        if any(word in question.lower() for word in ["summarize", "summary", "brief overview"]):
                            all_text = "\n\n".join(
                                doc.get("text", "")
                                for doc in engine.documents
                            )

                            if all_text.strip():
                                answer_text = make_summary(all_text, max_sentences=8)
                                st.markdown("### Document Summary")
                                st.write(answer_text)
                            else:
                                answer_text = "No document text is available."
                                st.warning(answer_text)

                        else:
                            result = engine.answer(question)

                            if isinstance(result, dict):
                                answer_text = result.get("answer", str(result))
                            else:
                                answer_text = str(result)

                            st.markdown(answer_text)

                            if isinstance(result, dict):
                                citations = result.get("citations", [])

                                if citations:
                                    with st.expander("📚 View Sources"):
                                        for citation in citations:
                                            st.write(citation)

                    except Exception as error:

                        answer_text = f"Unable to answer: {error}"
                        st.error(answer_text)

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer_text
            })


# --------------------------------------------------
# TAB 2 - ANALYTICS
# --------------------------------------------------

with tab2:

    st.subheader("📊 Document Analytics")

    if not engine.document_names():

        st.info("Upload documents to see analytics.")

    else:

        documents = engine.documents

        total_words = sum(
            len(doc.get("text", "").split())
            for doc in documents
        )

        total_characters = sum(
            len(doc.get("text", ""))
            for doc in documents
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Documents", len(documents))
        col2.metric("Total Words", f"{total_words:,}")
        col3.metric("Characters", f"{total_characters:,}")
        col4.metric("Knowledge Chunks", engine.chunk_count)

        st.divider()

        st.markdown("### 📄 Document Summary")

        for doc in documents:

            with st.expander(f"📘 {doc['name']}"):

                text_content = doc.get("text", "")

                st.write(
                    f"Words: {len(text_content.split()):,}"
                )

                st.write(
                    f"Characters: {len(text_content):,}"
                )

                st.write(text_content[:1500])

        st.divider()

        st.markdown("### 🔑 Most Frequent Keywords")

        all_text = " ".join(
            doc.get("text", "")
            for doc in documents
        ).lower()

        words = re.findall(r"\b[a-zA-Z]{4,}\b", all_text)

        stopwords = {
            "this", "that", "with", "from", "have",
            "will", "your", "their", "there", "which",
            "about", "were", "been", "being", "what",
            "when", "where", "then", "than", "also"
        }

        keywords = [
            word for word in words
            if word not in stopwords
        ]

        counts = Counter(keywords).most_common(15)

        if counts:

            chart_data = pd.DataFrame(
                counts,
                columns=["Keyword", "Frequency"]
            )

            st.bar_chart(
                chart_data.set_index("Keyword")
            )


# --------------------------------------------------
# TAB 3 - DOCUMENT EXPLORER
# --------------------------------------------------

with tab3:

    st.subheader("📁 Document Explorer")

    if not engine.document_names():

        st.info("No documents available.")

    else:

        selected_document = st.selectbox(
            "Select a document",
            engine.document_names()
        )

        selected_data = next(
            (
                doc for doc in engine.documents
                if doc["name"] == selected_document
            ),
            None
        )

        if selected_data:

            document_text = selected_data.get("text", "")

            st.metric(
                "Total Words",
                len(document_text.split())
            )

            search_term = st.text_input(
                "🔎 Search inside this document"
            )

            if search_term:

                matches = list(
                    re.finditer(
                        re.escape(search_term),
                        document_text,
                        re.IGNORECASE
                    )
                )

                st.write(f"Matches found: {len(matches)}")

                for match in matches[:20]:

                    start = max(0, match.start() - 100)
                    end = min(
                        len(document_text),
                        match.end() + 150
                    )

                    st.markdown(
                        f"> ...{document_text[start:end]}..."
                    )

            with st.expander("📖 View Extracted Text"):

                st.text_area(
                    "Document content",
                    document_text,
                    height=400
                )

            st.download_button(
                "⬇️ Download Extracted Text",
                data=document_text,
                file_name=f"{selected_document}.txt",
                mime="text/plain"
            )


# --------------------------------------------------
# TAB 4 - DOCUMENT COMPARISON
# --------------------------------------------------

with tab4:

    st.subheader("🔍 Compare Documents")

    document_names = engine.document_names()

    if len(document_names) < 2:

        st.info("Upload at least two documents to compare.")

    else:

        col1, col2 = st.columns(2)

        doc1_name = col1.selectbox(
            "First document",
            document_names,
            key="compare1"
        )

        doc2_name = col2.selectbox(
            "Second document",
            document_names,
            index=1,
            key="compare2"
        )

        if doc1_name == doc2_name:

            st.warning("Select two different documents.")

        else:

            doc1 = next(
                doc for doc in engine.documents
                if doc["name"] == doc1_name
            )

            doc2 = next(
                doc for doc in engine.documents
                if doc["name"] == doc2_name
            )

            def get_keywords(text):

                words = re.findall(
                    r"\b[a-zA-Z]{4,}\b",
                    text.lower()
                )

                return set(words)

            words1 = get_keywords(doc1["text"])
            words2 = get_keywords(doc2["text"])

            common = words1.intersection(words2)
            unique1 = words1.difference(words2)
            unique2 = words2.difference(words1)

            col1, col2, col3 = st.columns(3)

            col1.metric("Common Keywords", len(common))
            col2.metric("First Unique", len(unique1))
            col3.metric("Second Unique", len(unique2))

            st.markdown("### Shared Keywords")

            st.write(", ".join(sorted(common)[:100]) or "None")

            st.markdown("### Unique to First Document")

            st.write(", ".join(sorted(unique1)[:50]) or "None")

            st.markdown("### Unique to Second Document")

            st.write(", ".join(sorted(unique2)[:50]) or "None")


# --------------------------------------------------
# TAB 5 - SYSTEM INFORMATION
# --------------------------------------------------

with tab5:

    st.subheader("⚙️ System Information")

    st.markdown("### IntelliAssist AI Pro")

    st.write("Application: IntelliAssist AI Pro")

    st.write("Architecture: Local document processing and retrieval")

    st.write("Storage: SQLite")

    st.write("Interface: Streamlit")

    st.write("Search Engine:", engine.method)

    st.write("Documents:", len(engine.document_names()))

    st.write("Knowledge Chunks:", engine.chunk_count)

    st.divider()

    st.markdown("### Features")

    features = [
        "PDF, DOCX and TXT document processing",
        "Evidence-based question answering",
        "Document analytics",
        "Keyword frequency analysis",
        "Document comparison",
        "Text search and extraction",
        "SQLite persistent document storage",
        "High-contrast dark interface"
    ]

    for feature in features:
        st.markdown(f"✅ {feature}")

    st.divider()

    st.caption(
        "IntelliAssist AI Pro | Built for intelligent document understanding"
    )
