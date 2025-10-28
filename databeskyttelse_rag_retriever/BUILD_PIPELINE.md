# Build Pipeline: Fra PDF til Retrieval

Dette dokument forklarer hvordan hele RAG-systemet blev bygget fra bunden.

---

## 🔨 Pipeline Overview

```
Step 1: PDF → Markdown (struktureret)
Step 2: Markdown → Chunks (med metadata)
Step 3: Chunks → Embeddings → Vector Store
Step 4: Retrieval (query → relevant chunks)
```

---

## 📋 Step 1: PDF til Markdown

**Script:** `src/document_loader.py`

**Hvad den gør:**
- Parser PDF med PyMuPDF (fitz)
- Identificerer hierarki: Afsnit → Kapitel → § → Stk.
- Eksporterer til clean Markdown format

**Kør:**
```bash
cd src
python document_loader.py
```

**Output:** `output/databeskyttelsesloven.md`

**Hvorfor vigtigt:**
- Markdown giver visuel validering af parsing
- Bevarer dokumentstruktur
- Menneskelig QA mulig

---

## 📋 Step 2: Markdown til Chunks

**Script:** `src/chunker.py`

**Hvad den gør:**
- Parser Markdown fil
- Chunker per paragraf (§)
- Extraherer metadata (afsnit, kapitel, stykker)
- Tæller tokens (tiktoken)
- Eksporterer til JSON

**Kør:**
```bash
cd src
python chunker.py
```

**Output:** `output/chunks.json`

**Format:**
```json
{
  "chunk_id": "para_1",
  "paragraf": 1,
  "afsnit": "I",
  "afsnit_title": "Lovens anvendelsesområde",
  "kapitel": 1,
  "kapitel_title": "Indledende bestemmelser",
  "text": "§ 1\n\nStk. 1. Loven supplerer...",
  "token_count": 234
}
```

---

## 📋 Step 3: Chunks til Vector Store

**Script:** `build_vector_store.py` (ny - se nedenfor)

**Hvad den gør:**
- Loader chunks fra JSON
- Genererer embeddings (E5-large)
- Gemmer i Chroma database

**Kør:**
```bash
python build_vector_store.py
```

**Output:** `output/chroma_db/`

---

## 📋 Step 4: Retrieval

**Script:** `src/retriever.py` (hovedfunktion)

**Hvad den gør:**
- Loader vector store
- Encode query
- Semantic search
- Format output (LLM-ready)

**Kør:**
```bash
python demo.py
```

---

## 🚀 Alt-i-En: Rebuild Alt

**Script:** `rebuild_all.py` (ny - se nedenfor)

Kører hele pipelinen fra scratch:

```bash
python rebuild_all.py
```

Dette vil:
1. ✅ Parse PDF → Markdown
2. ✅ Chunk Markdown → JSON
3. ✅ Generate embeddings → Vector store
4. ✅ Test retrieval

**Tid:** ~5 minutter (mest embedding generation)

---

## 📊 Data Flow

```
databeskyttelseforordningen.pdf (input)
    ↓
    [document_loader.py]
    ↓
databeskyttelsesloven.md (output/intermediate)
    ↓
    [chunker.py]
    ↓
chunks.json (output/intermediate)
    ↓
    [build_vector_store.py]
    ↓
chroma_db/ (output/final)
    ↓
    [retriever.py]
    ↓
LLM-ready output
```

---

## 🔍 Hvordan Verificere Hvert Skridt

### Efter Step 1:
```bash
# Tjek markdown fil
cat output/databeskyttelsesloven.md | head -50

# Skal vise:
# Afsnit I Lovens anvendelsesområde
# Kapitel 1 Indledende bestemmelser
# § 1
# #### stk. 1
# ...
```

### Efter Step 2:
```bash
# Tjek chunks
python -c "import json; data=json.load(open('output/chunks.json')); print(f'{len(data)} chunks'); print(data[0])"

# Skal vise:
# 48 chunks
# {'chunk_id': 'para_1', 'paragraf': 1, ...}
```

### Efter Step 3:
```bash
# Tjek vector store
python -c "import chromadb; client=chromadb.PersistentClient('output/chroma_db'); print(client.get_collection('databeskyttelsesloven').count())"

# Skal vise:
# 48
```

### Efter Step 4:
```bash
python demo.py --quick
# Skal returnere relevante chunks
```

---

## 🛠️ Hvis Noget Går Galt

### "Markdown ser forkert ud"

Problem i document_loader.py regex patterns.

**Debug:**
```bash
cd src
python -c "from document_loader import extract_document_structure; import fitz; doc=fitz.open('../data/databeskyttelseforordningen.pdf'); text=chr(12).join([p.get_text() for p in doc]); s,c,p=extract_document_structure(text); print(f'{len(s)} afsnit, {len(c)} kapitler, {len(p)} paragraffer')"

# Forventet: 7 afsnit, 13 kapitler, 48 paragraffer
```

### "Chunks mangler metadata"

Problem i chunker.py parsing af markdown.

**Debug:**
```bash
cd src
python -c "import json; chunks=json.load(open('../output/chunks.json')); print([c for c in chunks if c['afsnit']==None])"

# Skal være tom liste []
```

### "Retrieval finder forkerte chunks"

Problem med embeddings eller query format.

**Debug:**
```bash
python -c "from src.retriever import retrieve_chunks; print(retrieve_chunks('test', top_k=1, format='plain'))"
```

---

## 📈 Performance Metrics

| Step | Tid | Output |
|------|-----|--------|
| 1. PDF→MD | ~2s | 1 fil (853 lines) |
| 2. MD→Chunks | ~1s | 48 chunks |
| 3. Chunks→VectorDB | ~120s | 3 MB database |
| 4. Retrieval | <0.1s | 3 chunks |

**Total rebuild tid:** ~5 minutter

---

## 💡 Design Decisions

### Hvorfor separate steps?

1. **Debugging:** Lettere at identificere hvor fejl opstår
2. **Validation:** Kan manuelt inspicere Markdown og chunks
3. **Iteration:** Kan justere chunking uden at re-parse PDF
4. **Transparency:** Hele processen er gennemsigtig

### Hvorfor Markdown som intermediate?

- **Human-readable:** Kan visuelt validere struktur
- **Version control:** Kan diff changes
- **Documentation:** Fungerer som dokumentation
- **Reusable:** Andre tools kan bruge Markdown

---

## 🔄 Hvis Loven Opdateres

```bash
# 1. Få ny PDF
cp ny_databeskyttelseslov.pdf data/databeskyttelseforordningen.pdf

# 2. Rebuild alt
python rebuild_all.py

# 3. Diff chunks (se hvad der ændrede)
python -c "import json; old=json.load(open('output/chunks_old.json')); new=json.load(open('output/chunks.json')); print('Nye §§:', set([c['paragraf'] for c in new]) - set([c['paragraf'] for c in old]))"

# 4. Test retrieval med gamle queries
python demo.py

# 5. Deploy
```

---

## 🎯 Key Takeaways

✅ **Modular:** Hver step er uafhængig  
✅ **Transparent:** Kan inspicere intermediate outputs  
✅ **Reproducible:** Alt kan rebuildes fra PDF  
✅ **Debuggable:** Kan isolere problemer  
✅ **Maintainable:** Nem at opdatere når loven ændres  

---

**Se også:**
- `src/document_loader.py` - PDF parsing implementation
- `src/chunker.py` - Chunking implementation  
- `build_vector_store.py` - Embedding generation
- `rebuild_all.py` - One-click rebuild

