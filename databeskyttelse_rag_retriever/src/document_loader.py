"""
PDF til Markdown konvertering med fuld strukturel hierarki

Dette script konverterer en PDF (dansk lovtekst) til et struktureret Markdown-dokument
med 4 niveauer:
  # Afsnit (roman numerals: I, II, III...)
  ## Kapitel (arabiske tal: 1, 2, 3...)
  ### § Paragraf (§ 1, § 2, § 3...)
  #### stk. Stykke (stk. 1, stk. 2, stk. 3...)

Perfekt til RAG-systemer: Hierarkisk struktur gør det nemt at chunke og tilføje metadata.

Kræver: PyMuPDF (fitz)
"""

import sys
import re
from pathlib import Path
import fitz


def extract_structure(pdf_path):
    """
    Udtræk dokument struktur fra PDF
    
    Returns:
        dict med 'sections', 'chapters', 'paragraphs', 'full_text'
    """
    doc = fitz.open(pdf_path)
    
    structure = {
        'sections': [],      # Afsnit I, II, III...
        'chapters': [],      # Kapitel 1, 2, 3...
        'paragraphs': [],    # § 1, § 2, § 3...
        'total_pages': len(doc),
        'full_text': ""
    }
    
    full_text = ""
    
    for page_num, page in enumerate(doc):
        text = page.get_text()
        full_text += text + "\n"
        
        # Find afsnit (Afsnit I, II, III...)
        sections = re.finditer(r'Afsnit\s+([IVXLCDM]+)\s*\n([^\n]+)', text)
        for match in sections:
            structure['sections'].append({
                'number': match.group(1),
                'title': match.group(2).strip(),
                'page': page_num + 1,
                'position': len(full_text) - len(text) + match.start()
            })
        
        # Find kapitler (Kapitel 1, 2, 3...)
        chapters = re.finditer(r'Kapitel\s+(\d+)\s*\n([^\n]+)', text)
        for match in chapters:
            structure['chapters'].append({
                'number': match.group(1),
                'title': match.group(2).strip(),
                'page': page_num + 1,
                'position': len(full_text) - len(text) + match.start()
            })
        
        # Find paragraffer (§ 1, § 2, § 3...) - KUN i begyndelsen af linje
        # Dette undgår at fange referencer som "lovens § 3"
        paragraphs = re.finditer(r'(?:^|\n)(§\s+(\d+)\.\s+([^\n]+))', text, re.MULTILINE)
        for match in paragraphs:
            actual_start = match.start(1)  # Start af gruppe 1 (§ X. ...)
            structure['paragraphs'].append({
                'number': int(match.group(2)),
                'title': match.group(3).strip(),
                'page': page_num + 1,
                'position': len(full_text) - len(text) + actual_start
            })
    
    structure['full_text'] = full_text
    doc.close()
    
    return structure


def extract_stykker_from_text(text: str) -> list:
    """
    Udtræk alle stykker (Stk. 1, 2, 3...) fra paragraf-tekst
    
    Håndterer også implicit Stk. 1 (når tekst starter direkte efter § X.)
    """
    stykker = []
    
    # Find alle eksplicitte "Stk. X" - KUN i begyndelsen af linje
    stk_matches = list(re.finditer(r'(?:^|\n)Stk\.\s*(\d+)\.?\s*', text, re.MULTILINE | re.IGNORECASE))
    
    # Find § X. titel i starten
    para_match = re.match(r'§\s*(\d+)\.\s*([^\n]*)\n', text)
    
    if not stk_matches:
        # Ingen eksplicitte stykker - hele teksten er implicit stk. 1
        clean_text = text.strip()
        if para_match:
            clean_text = text[para_match.end():].strip()
        
        clean_text = _clean_stykke_text(clean_text)
        
        if clean_text:
            return [{'number': 1, 'text': clean_text}]
        else:
            return []
    
    # Der er eksplicitte stykker
    first_explicit_stk = int(stk_matches[0].group(1))
    
    if first_explicit_stk > 1:
        # Der er implicit stk. 1 før første eksplicitte stykke
        stk_1_end = stk_matches[0].start()
        stk_1_text = text[:stk_1_end].strip()
        
        if para_match:
            stk_1_text = text[para_match.end():stk_1_end].strip()
        
        stk_1_text = _clean_stykke_text(stk_1_text)
        
        if stk_1_text:
            stykker.append({'number': 1, 'text': stk_1_text})
    
    # Håndter alle eksplicitte stykker
    for i, match in enumerate(stk_matches):
        stk_number = int(match.group(1))
        start_pos = match.end()
        
        if i < len(stk_matches) - 1:
            end_pos = stk_matches[i + 1].start()
        else:
            end_pos = len(text)
        
        stk_text = text[start_pos:end_pos].strip()
        stk_text = _clean_stykke_text(stk_text)
        
        if stk_text:
            stykker.append({
                'number': stk_number,
                'text': stk_text
            })
    
    return stykker


def _clean_stykke_text(text: str) -> str:
    """Rens stykke-tekst for uønskede elementer"""
    # Fjern "LOV nr XXX" linjer
    text = re.sub(r'LOV nr \d+ af \d+/\d+/\d+\s*\d*', '', text)
    # Fjern lone § symboler
    text = re.sub(r'\n\s*§\s*\n', '\n', text)
    text = re.sub(r'\n\s*§\s+\d+\.\s*$', '', text)
    text = re.sub(r'\n\s*§\s*$', '', text)
    # Fjern numre i starten (fejl fra parsing)
    text = re.sub(r'^\d+\.\s*', '', text)
    # Fjern Afsnit/Kapitel overskrifter der kan være i slutningen
    text = re.sub(r'\n\s*Afsnit\s+[IVXLCDM]+\s*\n.*$', '', text, flags=re.DOTALL)
    
    return text.strip()


def map_paragraphs_to_hierarchy(structure):
    """Map paragraffer til fuldt hierarki med afsnit, kapitel og stykker"""
    full_text = structure['full_text']
    paragraphs_orig = structure['paragraphs']
    sections = structure['sections']
    chapters = structure['chapters']
    
    paragraphs_with_hierarchy = []
    
    for i, paragraph in enumerate(paragraphs_orig):
        start_pos = paragraph['position']
        
        # Find slut position
        if i < len(paragraphs_orig) - 1:
            end_pos = paragraphs_orig[i + 1]['position']
        else:
            end_pos = len(full_text)
        
        content = full_text[start_pos:end_pos].strip()
        
        # Find tilhørende afsnit
        current_section = None
        for section in sections:
            if section['position'] <= start_pos:
                current_section = section
            else:
                break
        
        # Find tilhørende kapitel
        current_chapter = None
        for chapter in chapters:
            if chapter['position'] <= start_pos:
                current_chapter = chapter
            else:
                break
        
        # Udtræk stykker
        stykker = extract_stykker_from_text(content)
        
        paragraphs_with_hierarchy.append({
            'number': paragraph['number'],
            'title': paragraph['title'],
            'content': content,
            'stykker': stykker,
            'section': current_section,
            'chapter': current_chapter
        })
    
    # Sorter efter paragrafnummer
    paragraphs_with_hierarchy.sort(key=lambda x: x['number'])
    
    # Kombiner duplikerede paragraffer (samme nummer, spredt over sider)
    merged = []
    seen_numbers = {}
    
    for para in paragraphs_with_hierarchy:
        num = para['number']
        if num in seen_numbers:
            # Kombiner stykker
            existing = merged[seen_numbers[num]]
            existing_stk_nums = {s['number'] for s in existing['stykker']}
            for stk in para['stykker']:
                if stk['number'] not in existing_stk_nums:
                    existing['stykker'].append(stk)
            existing['stykker'].sort(key=lambda x: x['number'])
        else:
            seen_numbers[num] = len(merged)
            merged.append(para)
    
    return merged


def export_to_markdown(paragraphs, output_path):
    """
    Eksporter til Markdown med 4-niveau hierarki:
    
    # Afsnit I Indledende bestemmelser
    ## Kapitel 1 Lovens materielle anvendelsesområde
    ### § 1
    #### stk. 1
    Tekst...
    #### stk. 2
    Tekst...
    """
    lines = []
    
    current_section = None
    current_chapter = None
    
    for para in paragraphs:
        # Niveau 1: AFSNIT
        if para['section'] and para['section'] != current_section:
            current_section = para['section']
            if lines:
                lines.append("")
            lines.append(f"# Afsnit {current_section['number']} {current_section['title']}")
        
        # Niveau 2: KAPITEL
        if para['chapter'] and para['chapter'] != current_chapter:
            current_chapter = para['chapter']
            lines.append(f"## Kapitel {current_chapter['number']} {current_chapter['title']}")
        
        # Niveau 3: PARAGRAF
        lines.append(f"### § {para['number']}")
        
        # Niveau 4: STYKKER
        for stk in para['stykker']:
            lines.append(f"#### stk. {stk['number']}")
            lines.append(stk['text'])
        
        lines.append("")
    
    # Gem til fil
    markdown_content = "\n".join(lines)
    
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    
    return str(output_file), len(markdown_content)


def convert_pdf_to_markdown(pdf_path, output_path=None):
    """
    Hovedfunktion: Konverter PDF til struktureret Markdown
    
    Args:
        pdf_path: Sti til PDF-fil
        output_path: Sti til output Markdown-fil (valgfri)
    
    Returns:
        tuple: (output_file_path, file_size_bytes)
    """
    pdf_path = Path(pdf_path)
    
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF ikke fundet: {pdf_path}")
    
    if output_path is None:
        output_path = pdf_path.parent / f"{pdf_path.stem}_structured.md"
    
    print(f"📄 Læser PDF: {pdf_path.name}")
    structure = extract_structure(pdf_path)
    
    print(f"📊 Fundet:")
    print(f"   • {len(structure['sections'])} afsnit")
    print(f"   • {len(structure['chapters'])} kapitler")
    print(f"   • {len(structure['paragraphs'])} paragraffer")
    
    print(f"🗺️  Mapper hierarki...")
    paragraphs = map_paragraphs_to_hierarchy(structure)
    
    print(f"📝 Eksporterer til Markdown...")
    output_file, size = export_to_markdown(paragraphs, output_path)
    
    print(f"✅ Færdig!")
    print(f"📁 Output: {output_file}")
    print(f"📊 Størrelse: {size:,} tegn ({size/1024:.1f} KB)")
    
    return output_file, size


if __name__ == "__main__":
    # Eksempel på brug
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
        output_path = sys.argv[2] if len(sys.argv) > 2 else None
    else:
        # Standard: konverter databeskyttelsesloven
        pdf_path = "../data/databeskyttelseforordningen.pdf"
        output_path = "../output/databeskyttelsesloven.md"
    
    try:
        convert_pdf_to_markdown(pdf_path, output_path)
    except Exception as e:
        print(f"❌ FEJL: {e}")
        sys.exit(1)

