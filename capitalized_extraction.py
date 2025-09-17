import os
import pandas as pd
import pdfplumber
import pytesseract
import re
from datetime import datetime
import shutil

# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_date_capitalized(text):
    """Extract and capitalize date"""
    if not text:
        return ""
    
    date_patterns = [
        r'(\d{1,2}(?:ST|ND|RD|TH)?\s*[A-Z]+,?\s*\d{4})',
        r'(\d{1,2}[A-Z]*\s*[A-Z]+,?\s*\d{4})'
    ]
    
    for pattern in date_patterns:
        matches = re.findall(pattern, text.upper())
        if matches:
            date = matches[0].strip()
            # Add proper ordinal suffixes
            date = re.sub(r'(\d{1,2})([A-Z]*)', lambda m: m.group(1) + get_ordinal_suffix(int(m.group(1))), date)
            return date.upper()
    
    return ""

def get_ordinal_suffix(day):
    """Get ordinal suffix for day"""
    if 10 <= day % 100 <= 20:
        suffix = 'TH'
    else:
        suffix = {1: 'ST', 2: 'ND', 3: 'RD'}.get(day % 10, 'TH')
    return suffix

def extract_notice_capitalized(text):
    """Extract and capitalize notice"""
    if not text:
        return ""
    
    # Look for notice after RE:
    notice_match = re.search(r'RE:\s*(.+?)(?=\d{4})', text, re.DOTALL | re.IGNORECASE)
    if notice_match:
        notice = notice_match.group(1).strip()
        # Clean up the notice
        notice = re.sub(r'\s+', ' ', notice)
        notice = re.sub(r'[,\s]*$', '', notice)
        return notice.upper()
    
    return ""

def extract_taxpayer_capitalized(text):
    """Extract and capitalize taxpayer name"""
    if not text:
        return ""
    
    lines = text.split('\n')
    
    # Find PIN line and get taxpayer name after it
    for i, line in enumerate(lines):
        if 'PIN:' in line.upper():
            # Look in next few lines for taxpayer name
            for j in range(i+1, min(i+5, len(lines))):
                if j < len(lines):
                    potential_name = lines[j].strip()
                    
                    # Skip date patterns
                    if re.match(r'\d{1,2}[A-Z]*\s*[A-Z]+,?\s*\d{4}', potential_name.upper()):
                        continue
                    
                    # Skip P.O BOX lines
                    if re.match(r'P\.?\s*O\.?\s*BOX', potential_name.upper()):
                        continue
                    
                    # Valid taxpayer name
                    if len(potential_name) > 3 and not potential_name.upper().startswith('DEAR'):
                        return potential_name.upper()
            break
    
    return ""

def extract_pin_capitalized(text):
    """Extract and capitalize PIN"""
    if not text:
        return ""
    
    # Look for PIN pattern
    pin_match = re.search(r'PIN:\s*([A-Z]\d{9}[A-Z])', text.upper())
    if pin_match:
        return pin_match.group(1).upper()
    
    # Also try to fix common OCR errors
    pin_patterns = [
        r'PIN:\s*([A-Z]?\d{9}[A-Z]?)',
        r'PIN:\s*([A-Z]?[O0]\d{8}[A-Z]?)'
    ]
    
    for pattern in pin_patterns:
        matches = re.findall(pattern, text.upper())
        if matches:
            pin = matches[0]
            # Fix common OCR issues
            pin = pin.replace('O', '0')  # Replace O with 0
            if len(pin) == 11:
                return pin.upper()
    
    return ""

def extract_pre_amount_capitalized(text):
    """Extract pre-assessment amount and capitalize year"""
    if not text:
        return ""
    
    # Look for tax computation table or amounts
    amounts = []
    
    # Pattern for amounts with years
    year_amount_patterns = [
        r'(\d{4})[^\d]*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)[^\d]*(\d{4})',
        r'Tax at Rates[^\d]*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        r'Taxable Income[^\d]*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)'
    ]
    
    for pattern in year_amount_patterns:
        matches = re.findall(pattern, text)
        for match in matches:
            if isinstance(match, tuple):
                # Check which part is year and which is amount
                for part in match:
                    if ',' in part or (len(part) > 4 and '.' in part):
                        amounts.append(part)
            else:
                amounts.append(match)
    
    # Return the most significant amount found
    if amounts:
        # Sort by length/value to get the most significant amount
        amounts = sorted(amounts, key=lambda x: len(x.replace(',', '').replace('.', '')), reverse=True)
        return amounts[0].upper()
    
    return ""

def extract_station_capitalized(text):
    """Extract and capitalize station"""
    if not text:
        return ""
    
    # Enhanced patterns for different P.O BOX formats
    patterns = [
        r'P\.?\s*O\.?\s*BOX\s+[\d\-]+\s*,?\s*([A-Z][A-Z\s]+)',
        r'P\.?\s*O\.?\s*Box:\s+[\d\-]+[\s\-]*([A-Z][A-Za-z\s]*\.?)',
        r'BOX\s+[\d\-]+\s*,?\s*([A-Z][A-Z\s]+)'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            station = match.group(1).strip()
            station = station.replace('.', '').replace(',', '')
            station = re.sub(r'\s+', ' ', station)
            # Remove common suffixes
            station = re.sub(r'\s+(KENYA|KRA|AUTHORITY).*$', '', station, flags=re.IGNORECASE)
            if len(station) > 2:
                return station.upper()
    
    # Also check lines after P.O BOX
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if re.search(r'P\.?\s*O\.?\s*Box?:?\s+[\d\-]+', line, re.IGNORECASE):
            # Check next few lines
            for j in range(i+1, min(i+4, len(lines))):
                if j < len(lines):
                    next_line = lines[j].strip()
                    # Look for station names
                    if re.match(r'^[A-Z]{3,}\.?$', next_line.upper()):
                        return next_line.replace('.', '').upper()
                    elif re.match(r'^[A-Z][a-z]{2,}\.?$', next_line) and len(next_line.replace('.', '')) > 2:
                        return next_line.replace('.', '').upper()
    
    return ""

def extract_officer_capitalized(text):
    """Extract and capitalize officer name"""
    if not text:
        return ""
    
    # Enhanced patterns for officer extraction
    officer_patterns = [
        r'hesitate to contact\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        r'contact\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+on\s+phone',
        r'Officer[:\s]*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        r'Mr\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        r'Ms\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)'
    ]
    
    for pattern in officer_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            officer = match.strip()
            # Validate officer name (should have at least 2 words)
            if len(officer.split()) >= 2:
                return officer.upper()
    
    return ""

def process_all_pdfs_capitalized():
    """Process all PDFs with capitalized output"""
    print("=== PROCESSING ALL PDFs WITH CAPITALIZATION ===")
    
    pdf_files = [f'input{i}.pdf' for i in range(1, 8)]
    all_data = []
    
    for pdf_file in pdf_files:
        if not os.path.exists(pdf_file):
            print(f"Warning: {pdf_file} not found, skipping...")
            continue
        
        print(f"\nProcessing {pdf_file}...")
        
        # Clear OCR cache by copying to input.pdf
        if os.path.exists('input.pdf'):
            os.remove('input.pdf')
        shutil.copy2(pdf_file, 'input.pdf')
        
        with pdfplumber.open('input.pdf') as pdf:
            print(f"  {len(pdf.pages)} pages found")
            
            for page_num in range(len(pdf.pages)):
                page = pdf.pages[page_num]
                
                # Convert to image and OCR
                img = page.within_bbox((0, 0, page.width, page.height)).to_image(resolution=300)
                pil_img = img.original
                
                # OCR the page
                ocr_text = pytesseract.image_to_string(pil_img, config='--psm 6')
                
                # Skip pages without meaningful content
                if len(ocr_text.strip()) < 100:
                    continue
                
                # Extract all fields with capitalization
                date = extract_date_capitalized(ocr_text)
                notice = extract_notice_capitalized(ocr_text)
                taxpayer = extract_taxpayer_capitalized(ocr_text)
                pin = extract_pin_capitalized(ocr_text)
                pre_amount = extract_pre_amount_capitalized(ocr_text)
                station = extract_station_capitalized(ocr_text)
                officer = extract_officer_capitalized(ocr_text)
                
                # Only add record if we have at least taxpayer name or PIN
                if taxpayer or pin:
                    record = {
                        'Date': date,
                        'Notice': notice,
                        'Taxpayer Name': taxpayer,
                        'PIN': pin,
                        'Pre Amount': pre_amount,
                        'Final Amount': '',  # Left empty as requested
                        'Station': station,
                        'Officer': officer
                    }
                    
                    all_data.append(record)
                    print(f"    Page {page_num + 1}: {taxpayer[:30]}... | {pin}")
    
    # Create DataFrame and save
    df = pd.DataFrame(all_data)
    
    # Remove any duplicate records
    df = df.drop_duplicates()
    
    # Save to Excel
    filename = f"CAPITALIZED_KRA_EXTRACTION_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(filename, index=False)
    
    print(f"\n=== CAPITALIZED EXTRACTION COMPLETE ===")
    print(f"Total records extracted: {len(df)}")
    print(f"Saved to: {filename}")
    
    # Show sample
    print(f"\nSample records:")
    for i in range(min(3, len(df))):
        record = df.iloc[i]
        print(f"  {i+1}. {record['Taxpayer Name']} | {record['PIN']} | {record['Station']}")
    
    return filename

if __name__ == "__main__":
    result_file = process_all_pdfs_capitalized()
    print(f"\n✅ CAPITALIZED EXTRACTION COMPLETE: {result_file}")
