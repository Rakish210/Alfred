import fitz
import json
import re
import sys

def parse_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text() + "\n"
    doc.close()
    
    lines = [l.strip() for l in text.split('\n')]
    lines = [l for l in lines if l]  # Remove empty lines
    
    units = {'Ad', 'Tk', 'Tk.', 'm', 'm²', 'm³', 'm2', 'm3', 'Sa', 'Adet', 
             'Takım', 'm.', 'Ad.', 'kg', 'Lt', 'm².', 'm³.', 'm³', 'Tk,', 
             'Ad,', 'cm', 'cm.', 'mm', 'mm.'}
    
    def is_poz_start(line):
        return bool(re.match(r'^25\.\d+\.\d+', line))
    
    def extract_poz(line):
        m = re.match(r'^(25\.\d+\.\d+)\s*(.*)', line)
        if m:
            return m.group(1), m.group(2).strip()
        return None, None
    
    def is_unit(line):
        return line in units or line.rstrip('.') in units or line.rstrip(',') in units
    
    def is_price(line):
        return bool(re.match(r'^[\d\.]+,\d{2}$', line))
    
    entries = {}
    current_section = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        
        # Track section headers
        if not is_poz_start(line) and not is_unit(line) and not is_price(line) and len(line) >= 9 and not line.startswith("(") and not any(w in line.upper() for w in ["GÜNCEL", "ENDEKS", "BİRİM", "FİYAT", "MONTAJ", "TÜİK", "BEDeli".upper()]):
            current_section = line
            i += 1
            continue
        
        if is_poz_start(line):
            poz, desc_part = extract_poz(line)
            i += 1
            
            # Collect additional description lines until we hit a unit
            desc_lines = [desc_part] if desc_part else []
            while i < len(lines) and not is_unit(lines[i]) and not is_poz_start(lines[i]) and not is_price(lines[i]):
                desc_lines.append(lines[i])
                i += 1
            
            description = " ".join(desc_lines).strip()
            
            # Unit
            unit = lines[i] if i < len(lines) else ""
            i += 1
            
            # Birim Fiyat
            birim_fiyat = ""
            if i < len(lines) and is_price(lines[i]):
                birim_fiyat = lines[i]
                i += 1
            
            # Montaj Bedeli
            montaj_bedeli = ""
            if i < len(lines) and is_price(lines[i]):
                montaj_bedeli = lines[i]
                i += 1
            
            entries[poz] = {
                "section": current_section,
                "description": description,
                "full_description": description + " (" + current_section + ")" if description else current_section,
                "unit": unit,
                "birim_fiyat": birim_fiyat,
                "montaj_bedeli": montaj_bedeli
            }
        else:
            i += 1
    
    return entries

if __name__ == "__main__":
    pdf_path = sys.argv[1]
    output_path = sys.argv[2]
    entries = parse_pdf(pdf_path)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
    print(f"Parsed {len(entries)} entries from {pdf_path}")
    print(f"Saved to {output_path}")
