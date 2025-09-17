import os
import pandas as pd
import pdfplumber
import pytesseract
import re
from datetime import datetime
import shutil

# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_station_kra(text):
    """Extract STATION - KRA FORMATTED: name after P.O BOX line"""
    if not text:
        return ""
    
    # Pattern 1: Station on same line as P.O BOX
    po_box_patterns = [
        r'P\.?\s*O\.?\s*BOX\s+[\d\-]+\s+([A-Z][A-Z\s]+)',
        r'P\.?\s*O\.?\s*Box\s+[\d\-]+\s+([A-Z][A-Z\s]+)',
        r'BOX\s+[\d\-]+\s+([A-Z][A-Z\s]+)',
        r'P\.O\.\s*BOX\s+[\d\-]+\s*([A-Z][A-Z\s]+)',
        r'P\.O\s+BOX\s+[\d\-]+\s*([A-Z][A-Z\s]+)'
    ]
    
    for pattern in po_box_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            station = match.group(1).strip()
            station = re.sub(r'\s+', ' ', station)
            station = re.sub(r'\s+(KENYA|KRA|AUTHORITY).*$', '', station, flags=re.IGNORECASE)
            if len(station) > 2:
                return station.upper()
    
    # Pattern 2: Station on line AFTER P.O BOX (like LODWAR case)
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if re.search(r'P\.?\s*O\.?\s*BOX\s+[\d\-]+', line, re.IGNORECASE):
            # Check next few lines for station name
            for j in range(i+1, min(i+4, len(lines))):
                if j < len(lines):
                    next_line = lines[j].strip()
                    # Look for uppercase location names (like LODWAR)
                    if re.match(r'^[A-Z]{3,}\.?$', next_line):
                        return next_line.replace('.', '').strip()
                    # Also check for title case locations
                    elif re.match(r'^[A-Z][a-z]+\.?$', next_line) and len(next_line.replace('.', '')) > 3:
                        return next_line.replace('.', '').upper().strip()
    
    return ""

def update_stations_in_final_document():
    """Update station information in the final document by re-processing each PDF"""
    print("=== UPDATING STATIONS IN FINAL DOCUMENT ===")
    
    # Load the latest final document
    final_file = "FINAL_KRA_FORMATTED_ALL_7_PDFS_20250917_102716.xlsx"
    
    if not os.path.exists(final_file):
        print(f"ERROR: {final_file} not found!")
        return
    
    # Load the Excel file
    df = pd.read_excel(final_file)
    print(f"Loaded {len(df)} records from {final_file}")
    
    # Current station stats
    current_stations = (df['Station'].notna() & (df['Station'] != '')).sum()
    print(f"Current station fill rate: {current_stations}/{len(df)} ({current_stations/len(df)*100:.1f}%)")
    
    # Process each PDF to extract stations
    station_updates = 0
    pdf_files = ['input1.pdf', 'input2.pdf', 'input3.pdf', 'input4.pdf', 'input5.pdf', 'input6.pdf', 'input7.pdf']
    
    for pdf_num, pdf_file in enumerate(pdf_files, 1):
        if not os.path.exists(pdf_file):
            print(f"WARNING: {pdf_file} not found, skipping...")
            continue
            
        print(f"\n=== PROCESSING {pdf_file} FOR STATIONS ===")
        
        # Clear cache and copy
        if os.path.exists('input.pdf'):
            os.remove('input.pdf')
        shutil.copy2(pdf_file, 'input.pdf')
        
        # Extract stations from first few pages
        stations_found = []
        with pdfplumber.open('input.pdf') as pdf:
            for page_num in range(min(10, len(pdf.pages))):  # Check first 10 pages
                page = pdf.pages[page_num]
                
                # Convert to image and OCR
                img = page.within_bbox((0, 0, page.width, page.height)).to_image(resolution=300)
                pil_img = img.original
                
                # OCR the page
                ocr_text = pytesseract.image_to_string(pil_img, config='--psm 6')
                
                # Extract station
                station = extract_station_kra(ocr_text)
                if station and station not in stations_found:
                    stations_found.append(station)
                    print(f"  Found station: {station} (page {page_num + 1})")
        
        # Update records from this PDF with found stations
        pdf_station = stations_found[0] if stations_found else ""
        
        # Find records that likely came from this PDF (approximate by position)
        start_idx = 0
        for i in range(pdf_num - 1):
            prev_pdf = f'input{i+1}.pdf'
            if prev_pdf in ['input1.pdf', 'input2.pdf', 'input3.pdf', 'input4.pdf', 'input5.pdf', 'input6.pdf', 'input7.pdf']:
                # Estimate records per PDF based on our previous results
                records_per_pdf = {
                    'input1.pdf': 26, 'input2.pdf': 10, 'input3.pdf': 24, 'input4.pdf': 21,
                    'input5.pdf': 27, 'input6.pdf': 30, 'input7.pdf': 33
                }
                start_idx += records_per_pdf.get(prev_pdf, 20)
        
        # Estimate end index
        records_per_pdf = {
            'input1.pdf': 26, 'input2.pdf': 10, 'input3.pdf': 24, 'input4.pdf': 21,
            'input5.pdf': 27, 'input6.pdf': 30, 'input7.pdf': 33
        }
        end_idx = start_idx + records_per_pdf.get(pdf_file, 20)
        
        # Update stations for this PDF's records
        if pdf_station:
            for idx in range(start_idx, min(end_idx, len(df))):
                if pd.isna(df.at[idx, 'Station']) or df.at[idx, 'Station'] == '':
                    df.at[idx, 'Station'] = pdf_station
                    station_updates += 1
        
        print(f"  Updated {min(end_idx, len(df)) - start_idx} records with station: {pdf_station}")
    
    # Save updated file
    new_filename = f"FINAL_KRA_FORMATTED_ALL_7_PDFS_STATIONS_FIXED_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(new_filename, index=False)
    
    # Final stats
    final_stations = (df['Station'].notna() & (df['Station'] != '')).sum()
    print(f"\n=== STATION UPDATE COMPLETE ===")
    print(f"Station updates made: {station_updates}")
    print(f"Final station fill rate: {final_stations}/{len(df)} ({final_stations/len(df)*100:.1f}%)")
    print(f"Improvement: {final_stations - current_stations} additional stations")
    print(f"Saved to: {new_filename}")
    
    return new_filename

if __name__ == "__main__":
    result_file = update_stations_in_final_document()
    if result_file:
        print(f"\n✅ SUCCESS: Updated document saved as {result_file}")
