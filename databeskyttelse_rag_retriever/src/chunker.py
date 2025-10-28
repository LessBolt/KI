"""
TRIN 3: CHUNKING STRATEGIER - BASELINE
======================================
Strategi: Chunk per Paragraf (simpel baseline)

Hver § bliver én chunk, uanset størrelse.
Dette er baseline for at sammenligne med adaptive chunking.
"""

import re
import json
import sys
from pathlib import Path
from typing import List, Dict, Any
import tiktoken


def count_tokens(text: str, model: str = "gpt-4") -> int:
    """Tæl tokens i tekst"""
    encoding = tiktoken.encoding_for_model(model)
    return len(encoding.encode(text))


def parse_markdown_to_chunks(markdown_path: str) -> List[Dict[str, Any]]:
    """
    Parser Markdown fil og laver chunks per paragraf.
    
    Input: Markdown fil med struktur:
        # AFSNIT X: Titel
        ## Kapitel Y: Titel  
        ### § Z
        #### stk. 1
        tekst...
        #### stk. 2
        tekst...
    
    Output: Liste af chunks (én per §)
    """
    
    with open(markdown_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    chunks = []
    
    # Split på paragraffer (### §)
    sections = content.split('\n### § ')
    
    # Skip første del (før første §)
    if not sections[0].strip().startswith('§'):
        sections = sections[1:]
    else:
        # Hvis første del er en § (ingen tekst før), behold alt
        sections[0] = sections[0].replace('### § ', '')
    
    # Track current hierarchical context
    current_afsnit = None
    current_afsnit_title = None
    current_kapitel = None
    current_kapitel_title = None
    
    for section in sections:
        if not section.strip():
            continue
        
        # Parse § nummer (første linje)
        lines = section.split('\n')
        para_line = lines[0].strip()
        
        # Extract § nummer
        para_match = re.match(r'^(\d+)', para_line)
        if not para_match:
            continue
        
        para_num = int(para_match.group(1))
        
        # Resten er § tekst (kan indeholde stykker)
        para_text_lines = lines[1:]
        
        # Find Afsnit og Kapitel i teksten OVER denne § (backscan)
        # Vi kigger bagud i content til denne § position
        para_position = content.find(f'### § {section}')
        text_before_para = content[:para_position]
        
        # Find seneste Afsnit (# Afsnit I ...)
        afsnit_matches = list(re.finditer(r'^# Afsnit ([IVXLCDM]+)\s+(.+)$', text_before_para, re.MULTILINE))
        if afsnit_matches:
            last_afsnit = afsnit_matches[-1]
            current_afsnit = last_afsnit.group(1)
            current_afsnit_title = last_afsnit.group(2).strip()
        
        # Find seneste Kapitel (## Kapitel 1 ...)
        kapitel_matches = list(re.finditer(r'^## Kapitel (\d+)\s+(.+)$', text_before_para, re.MULTILINE))
        if kapitel_matches:
            last_kapitel = kapitel_matches[-1]
            current_kapitel = int(last_kapitel.group(1))
            current_kapitel_title = last_kapitel.group(2).strip()
        
        # Saml § tekst (inkl. overskrift hvis den har titel)
        para_title_match = re.match(r'^\d+\.\s+(.+)$', para_line)
        para_title = para_title_match.group(1).strip() if para_title_match else None
        
        # Saml fuld tekst for denne §
        full_para_text = '\n'.join(para_text_lines).strip()
        
        # Extract stykker (#### stk. X)
        stykker = []
        stk_sections = re.split(r'\n#### stk\. (\d+)\n', full_para_text)
        
        # Hvis der er stykker
        if len(stk_sections) > 1:
            # stk_sections[0] er tekst før første stk (burde være tom)
            # Derefter veksler det: [stk_num, stk_text, stk_num, stk_text, ...]
            for i in range(1, len(stk_sections), 2):
                if i + 1 < len(stk_sections):
                    stk_num = int(stk_sections[i])
                    stk_text = stk_sections[i + 1].strip()
                    stykker.append({
                        'number': stk_num,
                        'text': stk_text,
                        'tokens': count_tokens(stk_text)
                    })
        
        # Hvis ingen stykker fundet, hele teksten er ét "virtuelt" stk. 1
        if not stykker and full_para_text:
            stykker.append({
                'number': 1,
                'text': full_para_text,
                'tokens': count_tokens(full_para_text)
            })
        
        # Lav chunk (hele § som én chunk)
        chunk_text_parts = []
        
        # Start med § overskrift
        if para_title:
            chunk_text_parts.append(f"§ {para_num}. {para_title}\n")
        else:
            chunk_text_parts.append(f"§ {para_num}\n")
        
        # Tilføj alle stykker
        for stk in stykker:
            chunk_text_parts.append(f"Stk. {stk['number']}. {stk['text']}\n")
        
        chunk_text = '\n'.join(chunk_text_parts).strip()
        
        # Lav chunk
        chunk = {
            'id': f"para_{para_num}",
            'type': 'paragraf',
            'text': chunk_text,
            'tokens': count_tokens(chunk_text),
            'metadata': {
                'paragraf': para_num,
                'paragraf_title': para_title,
                'kapitel': current_kapitel,
                'kapitel_title': current_kapitel_title,
                'afsnit': current_afsnit,
                'afsnit_title': current_afsnit_title,
                'stykker': [stk['number'] for stk in stykker],
                'stykker_count': len(stykker),
                'chunking_strategy': 'paragraf'
            }
        }
        
        chunks.append(chunk)
    
    return chunks


def calculate_statistics(chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Beregn statistik for chunks"""
    
    if not chunks:
        return {}
    
    tokens = [chunk['tokens'] for chunk in chunks]
    
    stats = {
        'total_chunks': len(chunks),
        'strategy': 'paragraf',
        'token_distribution': {
            'min': min(tokens),
            'max': max(tokens),
            'mean': sum(tokens) / len(tokens),
            'median': sorted(tokens)[len(tokens) // 2],
        },
        'token_ranges': {
            'under_100': sum(1 for t in tokens if t < 100),
            '100_400': sum(1 for t in tokens if 100 <= t <= 400),
            '400_800': sum(1 for t in tokens if 400 < t <= 800),
            'over_800': sum(1 for t in tokens if t > 800),
        },
        'optimal_range_percentage': (
            sum(1 for t in tokens if 100 <= t <= 400) / len(tokens) * 100
        )
    }
    
    return stats


def export_chunks(chunks: List[Dict[str, Any]], output_path: str):
    """Eksporter chunks til JSON"""
    
    # Beregn statistik
    stats = calculate_statistics(chunks)
    
    output = {
        'chunks': chunks,
        'statistics': stats,
        'metadata': {
            'chunking_strategy': 'paragraf',
            'description': 'Baseline: Chunk per paragraf (hele § som én chunk)',
            'model': 'gpt-4'
        }
    }
    
    # Gem JSON
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ Chunks eksporteret til: {output_path}")
    
    return output


def main():
    """Main function"""
    
    # Paths
    if len(sys.argv) > 1:
        markdown_path = sys.argv[1]
    else:
        # Default: læs fra output folder (relativ til script lokation)
        markdown_path = "../output/databeskyttelsesloven.md"
    
    if len(sys.argv) > 2:
        output_path = sys.argv[2]
    else:
        # Default: gem i output folder (relativ til script lokation)
        output_path = "../output/chunks.json"
    
    print("="*70)
    print("TRIN 3: CHUNKING - BASELINE (CHUNK PER PARAGRAF)")
    print("="*70)
    print(f"\n📖 Læser markdown: {markdown_path}")
    
    # Parse og chunk
    chunks = parse_markdown_to_chunks(markdown_path)
    
    print(f"\n✅ Parsed {len(chunks)} paragraffer")
    
    # Export
    output = export_chunks(chunks, output_path)
    
    # Print statistik
    stats = output['statistics']
    print("\n" + "="*70)
    print("STATISTIK")
    print("="*70)
    print(f"Total chunks:           {stats['total_chunks']}")
    print(f"Strategi:               {stats['strategy']}")
    print(f"\nToken distribution:")
    print(f"  Min:                  {stats['token_distribution']['min']}")
    print(f"  Max:                  {stats['token_distribution']['max']}")
    print(f"  Mean:                 {stats['token_distribution']['mean']:.1f}")
    print(f"  Median:               {stats['token_distribution']['median']}")
    print(f"\nToken ranges:")
    print(f"  Under 100:            {stats['token_ranges']['under_100']} ({stats['token_ranges']['under_100']/stats['total_chunks']*100:.1f}%)")
    print(f"  100-400 (optimal):    {stats['token_ranges']['100_400']} ({stats['token_ranges']['100_400']/stats['total_chunks']*100:.1f}%)")
    print(f"  400-800:              {stats['token_ranges']['400_800']} ({stats['token_ranges']['400_800']/stats['total_chunks']*100:.1f}%)")
    print(f"  Over 800:             {stats['token_ranges']['over_800']} ({stats['token_ranges']['over_800']/stats['total_chunks']*100:.1f}%)")
    print(f"\nOptimal range (100-400): {stats['optimal_range_percentage']:.1f}%")
    
    # Preview chunks
    print("\n" + "="*70)
    print("PREVIEW: Første 3 chunks")
    print("="*70)
    for i, chunk in enumerate(chunks[:3], 1):
        print(f"\n--- Chunk {i} ---")
        print(f"ID:       {chunk['id']}")
        print(f"Tokens:   {chunk['tokens']}")
        print(f"Metadata: § {chunk['metadata']['paragraf']}")
        if chunk['metadata']['paragraf_title']:
            print(f"          {chunk['metadata']['paragraf_title']}")
        print(f"          Kapitel {chunk['metadata']['kapitel']}: {chunk['metadata']['kapitel_title']}")
        print(f"          Afsnit {chunk['metadata']['afsnit']}: {chunk['metadata']['afsnit_title']}")
        print(f"          Stykker: {chunk['metadata']['stykker']}")
        print(f"\nText preview (første 200 chars):")
        print(chunk['text'][:200] + "...")
    
    print("\n" + "="*70)
    print("✅ DONE!")
    print("="*70)
    print(f"\nNæste skridt:")
    print(f"  1. Inspicer output: {output_path}")
    print(f"  2. Test retrieval quality")
    print(f"  3. Hvis nødvendigt: implementer adaptive chunking")
    print()


if __name__ == "__main__":
    main()

