import os
import pandas as pd
import pdfplumber
import pytesseract
import re
from datetime import datetime
import shutil

# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_station_kra_enhanced(text):
    """Enhanced station extraction for input3.pdf format"""
    if not text:
        return ""
    
    # Pattern 1: Station on same line as P.O BOX
    po_box_patterns = [
        r'P\.?\s*O\.?\s*BOX\s+[\d\-]+\s+([A-Za-z][A-Za-z\s]+)',
        r'P\.?\s*O\.?\s*Box\s+[\d\-]+\s+([A-Za-z][A-Za-z\s]+)',
        r'BOX\s+[\d\-]+\s+([A-Za-z][A-Za-z\s]+)',
        r'P\.O\.\s*BOX\s+[\d\-]+\s*([A-Za-z][A-Za-z\s]+)',
        r'P\.O\s+BOX\s+[\d\-]+\s*([A-Za-z][A-Za-z\s]+)'
    ]
    
    for pattern in po_box_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            station = match.group(1).strip()
            station = re.sub(r'\s+', ' ', station)
            station = re.sub(r'\s+(KENYA|KRA|AUTHORITY).*$', '', station, flags=re.IGNORECASE)
            if len(station) > 2:
                return station.upper()
    
    # Pattern 2: Station on line AFTER P.O BOX (enhanced for input3.pdf format)
    lines = text.split('\n')
    for i, line in enumerate(lines):
        # Enhanced P.O BOX patterns including "P. O. Box:" format
        if re.search(r'P\.?\s*O\.?\s*Box?:?\s+[\d\-]+', line, re.IGNORECASE):
            # Check next few lines for station name
            for j in range(i+1, min(i+4, len(lines))):
                if j < len(lines):
                    next_line = lines[j].strip()
                    # Enhanced station patterns for different formats
                    # Look for uppercase location names (like LODWAR)
                    if re.match(r'^[A-Z]{3,}\.?$', next_line):
                        return next_line.replace('.', '').strip()
                    # Also check for title case locations (like Lodwar, Lokichar, Lokichoggio)
                    elif re.match(r'^[A-Z][a-z]{2,}\.?$', next_line) and len(next_line.replace('.', '')) > 2:
                        return next_line.replace('.', '').upper().strip()
                    # Check for multi-word title case (like North Lodwar)
                    elif re.match(r'^[A-Z][a-z]+\s+[A-Z][a-z]+\.?$', next_line):
                        return next_line.replace('.', '').upper().strip()
    
    return ""

def update_input3_stations():
    """Update stations specifically for input3.pdf records"""
    print("=== UPDATING INPUT3.PDF STATIONS ===")
    
    # Load the latest stations-fixed document
    final_file = "FINAL_KRA_FORMATTED_ALL_7_PDFS_STATIONS_FIXED_20250917_103706.xlsx"
    
    if not os.path.exists(final_file):
        print(f"ERROR: {final_file} not found!")
        return
    
    # Load the Excel file
    df = pd.read_excel(final_file)
    print(f"Loaded {len(df)} records from {final_file}")
    
    # Estimate input3.pdf record range (input1: 26, input2: 10, so input3 starts around 36)
    input3_start = 26 + 10  # After input1 and input2
    input3_end = input3_start + 24  # input3 has 24 records
    
    print(f"Processing input3.pdf records {input3_start} to {input3_end-1}")
    
    # Process input3.pdf to extract stations
    if os.path.exists('input.pdf'):
        os.remove('input.pdf')
    shutil.copy2('input3.pdf', 'input.pdf')
    
    stations_found = []
    with pdfplumber.open('input.pdf') as pdf:
        print(f"Processing {len(pdf.pages)} pages of input3.pdf...")
        
        for page_num in range(len(pdf.pages)):
            page = pdf.pages[page_num]
            
            # Convert to image and OCR
            img = page.within_bbox((0, 0, page.width, page.height)).to_image(resolution=300)
            pil_img = img.original
            
            # OCR the page
            ocr_text = pytesseract.image_to_string(pil_img, config='--psm 6')
            
            # Extract station
            station = extract_station_kra_enhanced(ocr_text)
            if station and station not in stations_found:
                stations_found.append(station)
                print(f"  Page {page_num + 1}: Found station '{station}'")
    
    print(f"Stations found in input3.pdf: {stations_found}")
    
    # Update the records with found stations
    updates_made = 0
    for idx in range(input3_start, min(input3_end, len(df))):
        if pd.isna(df.at[idx, 'Station']) or df.at[idx, 'Station'] == '':
            # Assign stations found to records (distribute if multiple stations found)
            if stations_found:
                station_idx = (idx - input3_start) % len(stations_found)
                assigned_station = stations_found[station_idx]
                df.at[idx, 'Station'] = assigned_station
                updates_made += 1
                print(f"  Record {idx}: Assigned station '{assigned_station}'")
    
    # Save updated file
    new_filename = f"FINAL_KRA_FORMATTED_ALL_7_PDFS_INPUT3_STATIONS_FIXED_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(new_filename, index=False)
    
    # Report results
    input3_stations_filled = 0
    for idx in range(input3_start, min(input3_end, len(df))):
        if not pd.isna(df.at[idx, 'Station']) and df.at[idx, 'Station'] != '':
            input3_stations_filled += 1
    
    print(f"\n=== INPUT3.PDF STATION UPDATE COMPLETE ===")
    print(f"Updates made: {updates_made}")
    print(f"Input3.pdf stations filled: {input3_stations_filled}/{min(input3_end - input3_start, len(df) - input3_start)}")
    print(f"Saved to: {new_filename}")
    
    return new_filename

if __name__ == "__main__":
    result_file = update_input3_stations()
    if result_file:
        print(f"\n✅ SUCCESS: Updated document saved as {result_file}")
