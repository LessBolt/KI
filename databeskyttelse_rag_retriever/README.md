# RAG Retriever: Databeskyttelsesloven

**Udviklet af:** Andreas  
**Dato:** 27. oktober 2025  
**Opgave:** Information Retrieval system til databeskyttelseslovgivning

---

## 📋 Problemstilling

Informationssikkerhedsafdelingen får mange spørgsmål om databeskyttelseslovgivningen og har brug for et system der kan:
- Hjælpe med hurtigt at finde relevante lovparagraffer
- Understøtte studentermedhjælpere i at besvare henvendelser
- Fungere som retriever-del i en RAG-løsning

---

## 🎯 Løsning

Jeg har udviklet en **Information Retrieval (IR) pipeline** der tager et spørgsmål som input og returnerer relevante lovparagraffer formateret klar til en LLM.

### Arkitektur

```
PDF → Markdown → Chunks → Embeddings → Vector Store → Retrieval
```

### Hovedkomponenter

1. **Document Loader** (`document_loader.py`)
   - Parser PDF til struktureret Markdown
   - Bevarer hierarki: Afsnit → Kapitel → Paragraf → Stykke

2. **Chunker** (`chunker.py`)
   - Strategi: Chunk per paragraf
   - Inkluderer rig metadata (afsnit, kapitel, stykker)

3. **Retriever** (`retriever.py`)
   - Semantic search med `multilingual-e5-large`
   - Vector database: Chroma
   - LLM-ready output format

---

## 🤔 Designvalg & Begrundelser

### 1. PDF Parsing: PyMuPDF

**Valg:** `PyMuPDF` (fitz)

**Begrundelse:**
- Bedst til dansk tekst (bevarer tegnsætning korrekt)
- God layout-forståelse (vigtig for hierarkisk struktur)
- Hurtig og pålidelig

**Alternativer overvej**: PyPDF2, pypdf, pdfplumber

---

### 2. Chunking Strategi: Per Paragraf

**Valg:** Hver § (paragraf) bliver én chunk

**Begrundelse:**
- **Respekterer dokumentstruktur:** Juridiske dokumenter er struktureret omkring paragraffer
- **Token analyse viste:** 54% af paragraffer i optimal range (100-400 tokens)
- **Bevarer kontekst:** Hele § gives til LLM (bedre forståelse)
- **Metadata-rig:** Kan tracke afsnit, kapitel, og stykker

**Data:**
- 48 chunks total
- Mean tokens: 261 (perfekt for RAG)
- Kun 2 chunks over 800 tokens (4%)

**Overvejede alternativer:**
- **Per stykke:** Mere granulær, men mister kontekst
- **Adaptive:** Split store §§, men tilføjer kompleksitet
- **Fixed-size:** Ignorerer struktur

**Konklusion:** Per paragraf giver bedste balance mellem granularitet og kontekst.

---

### 3. Embedding Model: multilingual-e5-large

**Valg:** `intfloat/multilingual-e5-large`

**Begrundelse:**
- **State-of-the-art dansk support**
- **1024 dimensions:** God semantic forståelse
- **Gratis og lokal:** Ingen API costs
- **Instruction-aware:** Forstår forskellen mellem queries og dokumenter

**Retrieval kvalitet:**
- Semantisk matching: "filme personer" → finder "tv-overvågning" ✅
- Scores typisk 0.75-0.85 for relevante matches
- Top-3 retrieval dækker typisk det søgte

---

### 4. Vector Database: Chroma

**Valg:** Chroma (persistent)

**Begrundelse:**
- **Simpel integration:** Python-native
- **Metadata filtering:** Kan filtrere på afsnit/kapitel
- **Persistent storage:** Data gemmes lokalt
- **Hurtig:** <100ms query latency

---

## 🚀 Sådan Bruges Det

### Installation

```bash
pip install -r requirements.txt
```

### Kør Demo

```bash
python demo.py
```

Dette vil teste de 3 eksempel-queries fra opgaven og gemme resultater i `output/`.

### Brug Retriever Programmatisk

```python
from src.retriever import retrieve_chunks

# Input: Spørgsmål
query = "Hvem kan klage til tilsynsmyndigheden?"

# Output: Relevante chunks (LLM-ready format)
result = retrieve_chunks(query, top_k=3, format='llm')

print(result)
```

---

## 📊 Test Resultater

Jeg har testet med de 3 spørgsmål fra opgaven:

### Query 1: "Hvem kan klage til tilsynsmyndigheden?"
```
✅ Top resultat: § 39 (score: 0.759)
   "...den registrerede eller dennes repræsentant 
    kan indbringe..."
   
Vurdering: KORREKT - finder præcist den relevante paragraf
```

### Query 2: "Hvilke betingelser skal være til stede før behandling af personoplysninger må finde sted?"
```
✅ Top resultat: § 11 (score: 0.807)
   "Private må behandle oplysninger om personnummer, når..."
   
Vurdering: RELEVANT - finder behandlingsbetingelser
```

### Query 3: "Hvornår skal databeskyttelsesforordningen ikke anvendes?"
```
✅ Top resultat: § 3 (score: 0.780)
   "Loven og databeskyttelsesforordningen finder ikke 
    anvendelse på..."
   
Vurdering: KORREKT - finder undtagelser
```

Se `output/test_results.txt` for fulde resultater.

---

## ⚡ Performance

- **Retrieval latency:** <100ms per query
- **Chunks genereret:** 48
- **Database størrelse:** ~3 MB
- **Memory usage:** ~2 GB (model loaded)

---

## 📁 Projektstruktur

```
databeskyttelse_rag_retriever/
├── README.md                    # Denne fil (start her!)
├── REFLEKSIONER.md              # Svar på refleksionsspørgsmål
├── BUILD_PIPELINE.md            # ⭐ Pipeline dokumentation
├── PRÆSENTATION.md              # Guide til præsentation
├── QUICK_START.md               # Hurtig kom-i-gang
├── requirements.txt             # Dependencies
├── demo.py                      # Demo script
├── build_vector_store.py        # Step 3: Generer embeddings
├── rebuild_all.py               # Rebuild hele pipeline
├── data/
│   └── databeskyttelseforordningen.pdf
├── src/
│   ├── retriever.py             # ⭐ HOVEDFUNKTION (Retrieval)
│   ├── document_loader.py       # Step 1: PDF → Markdown
│   └── chunker.py               # Step 2: Markdown → Chunks
└── output/
    ├── databeskyttelsesloven.md # Struktureret Markdown
    ├── chunks.json              # 48 chunks med metadata
    ├── chroma_db/               # Vector database
    └── test_results.txt         # Demo output
```

**Vigtigste filer:**
1. `README.md` - Denne fil (oversigt + designvalg)
2. `BUILD_PIPELINE.md` - Hvordan hele pipelinen virker
3. `src/retriever.py` - Hovedfunktionen (kodetest start her)
4. `demo.py` - Kørbar demonstration

---

## 🔮 Næste Skridt

For fuld RAG-løsning ville jeg:

1. **Integrere LLM** (GPT-4/Claude)
2. **Prompt engineering** (juridisk kontekst)
3. **Brugerflade** (web app med chat interface)
4. **Evaluering** (real user feedback)

Se `REFLEKSIONER.md` for dybere diskussion.

---

## 💡 Styrker ved Løsningen

✅ **Respekterer dokumentstruktur** - juridisk meningsfuld chunking  
✅ **Rig metadata** - kan tracke præcis kontekst  
✅ **Semantic search** - forstår betydning, ikke bare keywords  
✅ **LLM-ready output** - formateret til direkte brug  
✅ **Skalerbar** - kan nemt udvides til flere dokumenter  

---

## ⚠️ Begrænsninger & Overvejelser

Se `REFLEKSIONER.md` for diskussion af:
- Tekniske udfordringer
- Forretningsmæssige risici
- Alternative tilgange

---

**Tak for opgaven!** 🚀

