import io, re, json, math
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def extract_file(name, data):
    ext=name.lower().rsplit(".",1)[-1]
    if ext=="txt":
        try: return data.decode("utf-8"), 1
        except UnicodeDecodeError: return data.decode("latin-1"), 1
    if ext=="pdf":
        from pypdf import PdfReader
        reader=PdfReader(io.BytesIO(data)); pages=[]
        for i,p in enumerate(reader.pages):
            t=p.extract_text() or ""
            if t.strip(): pages.append((f"Page {i+1}",t))
        return pages, len(reader.pages)
    if ext=="docx":
        from docx import Document
        d=Document(io.BytesIO(data)); parts=[]
        for p in d.paragraphs:
            if p.text.strip(): parts.append(p.text)
        for ti,table in enumerate(d.tables,1):
            for row in table.rows: parts.append(" | ".join(c.text for c in row.cells))
        return [("Section", "\n".join(parts))], 1
    raise ValueError("Unsupported format. Use PDF, TXT or DOCX.")

def clean_text(s):
    s=s.replace("\x00"," ")
    return re.sub(r"[ \t]+"," ",s).strip()

def chunk_text(text, size=850, overlap=140):
    words=text.split()
    if not words: return []
    out=[]; start=0
    while start<len(words):
        end=min(len(words),start+size)
        out.append(" ".join(words[start:end]))
        if end==len(words): break
        start=end-overlap
    return out

class DocumentEngine:
    def __init__(self):
        self.documents=[]; self.chunks=[]; self.vectorizer=None; self.matrix=None
        self.encoder=None; self.embeddings=None; self.method="TF-IDF"
        try:
            from sentence_transformers import SentenceTransformer
            self.encoder=SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
            self.method="Sentence-Transformer"
        except Exception: pass
    @property
    def chunk_count(self): return len(self.chunks)
    def document_names(self): return [d["name"] for d in self.documents]
    def clear(self):
        self.documents=[]; self.chunks=[]; self.matrix=None; self.embeddings=None
    def add_file(self,name,data):
        extracted,pages=extract_file(name,data)
        page_items=extracted if isinstance(extracted,list) else [("Text",extracted)]
        full=[]
        for loc,txt in page_items:
            txt=clean_text(txt)
            if not txt: continue
            full.append(txt)
            for piece in chunk_text(txt):
                self.chunks.append({"document":name,"location":loc,"text":piece})
        if not full: raise ValueError("No readable text found. Scanned/image-only PDFs need OCR.")
        self.documents.append({"name":name,"text":"\n".join(full),"pages":pages})
        self._index()
    def _index(self):
        texts=[c["text"] for c in self.chunks]
        if self.encoder:
            self.embeddings=self.encoder.encode(texts,normalize_embeddings=True)
            self.method="Sentence-Transformer"
        else:
            self.vectorizer=TfidfVectorizer(stop_words="english",ngram_range=(1,2),max_features=50000)
            self.matrix=self.vectorizer.fit_transform(texts)
            self.method="TF-IDF fallback"
    def retrieve(self,query,k=5):
        if not self.chunks: return []
        if self.encoder and self.embeddings is not None:
            q=self.encoder.encode([query],normalize_embeddings=True)
            scores=(self.embeddings @ q[0]).tolist()
        else:
            if self.matrix is None: self._index()
            q=self.vectorizer.transform([query])
            scores=cosine_similarity(q,self.matrix).ravel().tolist()
        ranked=sorted(enumerate(scores),key=lambda x:x[1],reverse=True)[:k]
        return [(self.chunks[i],float(score)) for i,score in ranked if score>0.015]
    def answer(self,query):
        hits=self.retrieve(query)
        if not hits or hits[0][1]<0.035:
            return {"answer":"I could not find sufficiently relevant evidence in the uploaded documents to answer this reliably. Try using the exact topic, keyword, or phrase from the material.","sources":[],"method":self.method}
        # Evidence-first extractive response. Keep source wording intact and cite each passage.
        selected=[]
        for idx,(chunk,score) in enumerate(hits[:4],1):
            sentences=re.split(r"(?<=[.!?])\s+",chunk["text"])
            qterms=set(re.findall(r"\w+",query.lower()))
            ranked_s=sorted(sentences,key=lambda s:len(qterms & set(re.findall(r"\w+",s.lower()))),reverse=True)
            excerpt=" ".join(ranked_s[:2]).strip()
            if not excerpt: excerpt=chunk["text"][:450]
            selected.append((idx,chunk,score,excerpt[:700]))
        bullets="\n".join(f"- {ex} **[{i}]**" for i,ch,sc,ex in selected)
        answer=("### Evidence-based answer\nThe uploaded material contains the following passages most relevant to your question:\n\n"
                +bullets+"\n\n**Synthesis:** These excerpts are the retrieved evidence. Read them together; the system does not add facts that are absent from your files.")
        sources=[{"citation":i,"document":ch["document"],"location":ch["location"],"preview":ex} for i,ch,sc,ex in selected]
        return {"answer":answer,"sources":sources,"method":self.method}

def make_summary(text,max_sentences=8):
    sentences=[s.strip() for s in re.split(r"(?<=[.!?])\s+",text) if len(s.split())>5]
    if len(sentences)<=max_sentences: return " ".join(sentences)
    words=re.findall(r"\b[a-zA-Z]{3,}\b",text.lower())
    stop=set("the and for are with that this from have has was were will into your their about which when what where how".split())
    freq=Counter(w for w in words if w not in stop)
    scored=[]
    for i,s in enumerate(sentences):
        terms=re.findall(r"\b[a-zA-Z]{3,}\b",s.lower())
        score=sum(freq[t] for t in terms if t not in stop)/max(1,len(terms)) + (0.15 if i<3 else 0)
        scored.append((score,i,s))
    chosen=sorted(scored,reverse=True)[:max_sentences]
    return " ".join(s for _,_,s in sorted(chosen,key=lambda x:x[1]))

def analyze_text(text):
    t=text.lower()
    positive={"good","excellent","benefit","success","effective","improve","positive","easy","strong","support"}
    negative={"risk","problem","failure","poor","difficult","issue","limitation","error","threat","delay"}
    p=sum(t.count(w) for w in positive); n=sum(t.count(w) for w in negative)
    sentiment="Positive" if p>n*1.25 else "Negative" if n>p*1.25 else "Neutral / Mixed"
    intents={"Informational":sum(t.count(w) for w in ["what","how","why","overview","information"]),
             "Action-oriented":sum(t.count(w) for w in ["must","should","step","implement","submit","create"]),
             "Risk-focused":sum(t.count(w) for w in ["risk","issue","problem","limitation","threat"])}
    intent=max(intents,key=intents.get) if max(intents.values()) else "Informational"
    return {"sentiment":sentiment,"intent":intent}

def export_chat(messages):
    return json.dumps(messages,indent=2,ensure_ascii=False)
