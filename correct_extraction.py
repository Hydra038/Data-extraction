import os
import pandas as pd
import pdfplumber
import pytesseract
import re
from datetime import datetime
import shutil

# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_date_correct(text):
    """Extract date correctly from PDF text"""
    if not text:
        return ""
    
    # Look for date patterns like "26THAUGUST, 2025" or "27TH AUGUST, 2025"
    date_patterns = [
        r'(\d{1,2}(?:st|nd|rd|th|ST|ND|RD|TH)?[A-Za-z]*\s*[A-Za-z]+,?\s*\d{4})',
        r'(\d{1,2}\s*(?:st|nd|rd|th|ST|ND|RD|TH)?\s*[A-Za-z]+,?\s*\d{4})'
    ]
    
    for pattern in date_patterns:
        matches = re.findall(pattern, text)
        if matches:
            date_str = matches[0]
            # Clean up the date string
            date_str = re.sub(r'(\d{1,2})([A-Za-z]*)', r'\1', date_str)  # Remove attached letters
            return date_str.strip()
    
    return ""

def extract_pin_correct(text):
    """Extract PIN correctly"""
    if not text:
        return ""
    
    pin_match = re.search(r'PIN:\s*([A-Z]\d{9}[A-Z])', text)
    if pin_match:
        return pin_match.group(1)
    
    return ""

def extract_taxpayer_correct(text):
    """Extract taxpayer name correctly - should be after PIN line"""
    if not text:
        return ""
    
    lines = text.split('\n')
    
    for i, line in enumerate(lines):
        if 'PIN:' in line:
            # Look for taxpayer name in next few lines
            for j in range(i+1, min(i+5, len(lines))):
                if j < len(lines):
                    potential_name = lines[j].strip()
                    
                    # Skip date lines, P.O BOX lines, empty lines
                    if (potential_name and 
                        len(potential_name) > 3 and
                        not re.match(r'\d{1,2}[A-Za-z]*\s*[A-Za-z]+,?\s*\d{4}', potential_name) and
                        not potential_name.startswith('P.O') and
                        not potential_name.startswith('P. O') and
                        not potential_name.startswith('Dear') and
                        'BOX' not in potential_name.upper()):
                        
                        return potential_name
            break
    
    return ""

def extract_notice_correct(text):
    """Extract notice text correctly"""
    if not text:
        return ""
    
    # Look for RE: followed by notice text
    notice_match = re.search(r'RE:\s*(.+?)(?=\d{4}|$)', text, re.DOTALL)
    if notice_match:
        notice = notice_match.group(1).strip()
        # Clean up the notice
        notice = re.sub(r'\s+', ' ', notice)  # Clean multiple spaces
        notice = re.sub(r'[,\s]*$', '', notice)  # Remove trailing comma/spaces
        return notice
    
    return ""

def extract_station_correct(text):
    """Extract station from P.O BOX address"""
    if not text:
        return ""
    
    # Look for P.O BOX patterns and extract station
    lines = text.split('\n')
    
    for i, line in enumerate(lines):
        if re.search(r'P\.?\s*O\.?\s*Box?:?\s+[\d\-]+', line, re.IGNORECASE):
            # Check same line for station
            station_match = re.search(r'P\.?\s*O\.?\s*Box?:?\s+[\d\-]+[,\s]*([A-Za-z][A-Za-z\s]+)', line, re.IGNORECASE)
            if station_match:
                station = station_match.group(1).strip()
                station = re.sub(r'\s+(KENYA|KRA|AUTHORITY).*$', '', station, flags=re.IGNORECASE)
                if len(station) > 2:
                    return station.upper()
            
            # Check next line for station
            if i+1 < len(lines):
                next_line = lines[i+1].strip()
                if next_line and len(next_line) > 2:
                    # Check for station patterns
                    if re.match(r'^[A-Z]{3,}\.?$', next_line):
                        return next_line.replace('.', '').strip()
                    elif re.match(r'^[A-Z][a-z]{2,}\.?$', next_line):
                        return next_line.replace('.', '').upper().strip()
    
    return ""

def extract_pre_amount_correct(text):
    """Extract the main tax amount from computation"""
    if not text:
        return ""
    
    # Look for tax computation amounts
    lines = text.split('\n')
    
    # Look for key tax computation lines
    for line in lines:
        # Look for tax calculation line
        if ('Tax at' in line or 'tax @' in line.lower()) and ('30%' in line or '25%' in line):
            amount_match = re.search(r'(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?)', line)
            if amount_match:
                return amount_match.group(1)
        
        # Also look for significant amounts in computation
        if any(keyword in line.lower() for keyword in ['taxable income', 'tax due', 'assessment']):
            amounts = re.findall(r'(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?)', line)
            if amounts:
                # Return the largest amount found
                largest = max(amounts, key=lambda x: int(x.replace(',', '').split('.')[0]))
                return largest
    
    # Fallback: look for any significant amounts
    amounts = re.findall(r'(\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?)', text)
    if amounts:
        # Return the first significant amount (usually the tax amount)
        return amounts[0]
    
    return ""

def extract_officer_correct(text):
    """Extract officer name correctly"""
    if not text:
        return ""
    
    # Look for officer contact patterns
    officer_patterns = [
        r'hesitate\s+to\s+contact\s+([A-Za-z\s]+?)\s+on\s+phone',
        r'contact\s+([A-Za-z\s]+?)\s+on\s+phone',
        r'contact\s+([A-Za-z\s]+?)\s+through',
        r'Officer[:\s]*([A-Za-z\s]+?)(?:\s+on|\s+at|$)'
    ]
    
    for pattern in officer_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            officer = matches[0].strip()
            # Clean up officer name
            officer = re.sub(r'\s+', ' ', officer)
            if len(officer) > 3:
                return officer
    
    return ""

def process_single_page_correct(page_text):
    """Extract all fields from a single page correctly"""
    record = {
        'Date': extract_date_correct(page_text),
        'Notice': extract_notice_correct(page_text),
        'Taxpayer Name': extract_taxpayer_correct(page_text),
        'PIN': extract_pin_correct(page_text),
        'Pre Amount': extract_pre_amount_correct(page_text),
        'Final Amount': "",  # Leave empty as requested
        'Station': extract_station_correct(page_text),
        'Officer': extract_officer_correct(page_text)
    }
    
    return record

def extract_all_pdfs_correctly():
    """Extract data from all PDFs with correct logic"""
    print("=== CORRECT PDF EXTRACTION STARTING ===")
    
    all_records = []
    pdf_files = [f'input{i}.pdf' for i in range(1, 8)]
    
    for pdf_file in pdf_files:
        if not os.path.exists(pdf_file):
            print(f"WARNING: {pdf_file} not found, skipping...")
            continue
        
        print(f"\n=== PROCESSING {pdf_file} ===")
        
        # Clear OCR cache
        if os.path.exists('input.pdf'):
            os.remove('input.pdf')
        
        # Copy current PDF
        shutil.copy2(pdf_file, 'input.pdf')
        
        pdf_records = []
        
        with pdfplumber.open('input.pdf') as pdf:
            print(f"Processing {len(pdf.pages)} pages...")
            
            for page_num in range(len(pdf.pages)):
                page = pdf.pages[page_num]
                
                # Convert to image and OCR
                img = page.within_bbox((0, 0, page.width, page.height)).to_image(resolution=300)
                pil_img = img.original
                
                # OCR the page
                ocr_text = pytesseract.image_to_string(pil_img, config='--psm 6')
                
                # Extract record if it contains substantial content
                if len(ocr_text.strip()) > 100 and 'PIN:' in ocr_text:
                    record = process_single_page_correct(ocr_text)
                    
                    # Only add if we have key fields
                    if record['PIN'] or record['Taxpayer Name']:
                        pdf_records.append(record)
                        print(f"  Page {page_num + 1}: {record['Taxpayer Name'][:30]}...")
        
        print(f"Extracted {len(pdf_records)} records from {pdf_file}")
        all_records.extend(pdf_records)
    
    # Create DataFrame
    df = pd.DataFrame(all_records)
    
    # Save results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"CORRECT_KRA_EXTRACTION_{timestamp}.xlsx"
    df.to_excel(filename, index=False)
    
    print(f"\n=== EXTRACTION COMPLETE ===")
    print(f"Total records extracted: {len(df)}")
    print(f"Saved to: {filename}")
    
    # Show sample
    print(f"\n=== SAMPLE RECORDS ===")
    for i in range(min(3, len(df))):
        record = df.iloc[i]
        print(f"\nRecord {i+1}:")
        print(f"  Date: {record['Date']}")
        print(f"  Taxpayer: {record['Taxpayer Name']}")
        print(f"  PIN: {record['PIN']}")
        print(f"  Pre Amount: {record['Pre Amount']}")
        print(f"  Station: {record['Station']}")
        print(f"  Officer: {record['Officer']}")
    
    return filename

if __name__ == "__main__":
    result_file = extract_all_pdfs_correctly()
    print(f"\n✅ CORRECT EXTRACTION COMPLETE: {result_file}")
