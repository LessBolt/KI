# Quick Start Guide

## 🚀 Kom I Gang På 5 Minutter

### 1. Installation

```bash
# Installer dependencies
pip install -r requirements.txt
```

**OBS:** Første gang downloader `sentence-transformers` embedding modellen (~2GB). Dette tager 2-3 minutter.

---

### 2. Kør Demo

```bash
# Fuld demo med alle 3 test queries
python demo.py

# Eller quick test
python demo.py --quick
```

---

### 3. Brug Programmatisk

```python
from src.retriever import retrieve_chunks

# LLM-ready format
result = retrieve_chunks(
    query="Hvem kan klage til tilsynsmyndigheden?",
    top_k=3,
    format='llm'
)

print(result)
```

---

## 📁 Projektstruktur

```
databeskyttelse_rag_retriever/
├── README.md              # Fuld dokumentation
├── REFLEKSIONER.md        # Svar på refleksionsspørgsmål  
├── PRÆSENTATION.md        # Guide til præsentation
├── requirements.txt       # Dependencies
├── demo.py               # Demo script
├── data/
│   └── databeskyttelseforordningen.pdf
├── src/
│   ├── retriever.py      # ⭐ HOVEDFUNKTION
│   ├── chunker.py        # Chunking logic
│   └── document_loader.py # PDF parsing
└── output/
    ├── chroma_db/        # Vector database
    └── test_results.txt  # Demo output
```

---

## 🎯 Hovedfunktion

```python
retrieve_chunks(query: str, top_k: int = 3, format: str = 'llm') -> str
```

**Input:** Spørgsmål om informationssikkerhed  
**Output:** Relevante chunks formateret til LLM

**Formats:**
- `'llm'`: LLM-ready (inkl. instruktion, metadata)
- `'plain'`: Human-readable (til terminal)

---

## ✅ Test Queries

Fra opgaven:

```python
queries = [
    "Hvem kan klage til tilsynsmyndigheden?",
    "Hvilke betingelser skal være til stede før behandling af personoplysninger må finde sted?",
    "Hvornår skal databeskyttelsesforordningen ikke anvendes?"
]
```

---

## 📊 Forventet Output

```
KONTEKST FRA DATABESKYTTELSESLOVEN:

[CHUNK 1 - § 39]
Afsnit VII: Retsmidler, ansvar, sanktioner...
Kapitel 12: Retsmidler, ansvar og sanktioner

§ 39
Stk. 2. Tilsynsmyndighedernes afgørelser...
den registrerede eller dennes repræsentant...

───────────────────────────────────────────────────

Besvar følgende spørgsmål UDELUKKENDE baseret 
på konteksten ovenfor.

SPØRGSMÅL: Hvem kan klage til tilsynsmyndigheden?
```

---

## 🐛 Troubleshooting

### "ModuleNotFoundError: No module named 'sentence_transformers'"

```bash
pip install sentence-transformers torch
```

### "FileNotFoundError: chroma_db"

Vector store er inkluderet i `output/chroma_db/`. Hvis den mangler, kontakt mig.

### Model download fejler

```bash
# Manuel download
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('intfloat/multilingual-e5-large')"
```

---

## 💬 Support

Kontakt Andreas hvis problemer.

**God fornøjelse!** 🚀

