#!/usr/bin/env python3
"""
Improved KRA Tax Notice Parser with Enhanced Multi-Year Support
Handles officer names from second pages and multi-year tax computations.
"""

import pdfplumber
import pandas as pd
import re
import os
from datetime import datetime
import pytesseract
from PIL import Image
import io

def setup_tesseract():
    """Configure Tesseract OCR settings"""
    # Common Tesseract paths on Windows
    tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Users\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"
    ]
    
    for path in tesseract_paths:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            print(f"[OK] Found Tesseract at: {path}")
            return True
    
    print("[ERROR] Tesseract not found. Please install Tesseract OCR.")
    return False

def get_text_from_pdf_with_fallback(pdf_path, page_num):
    """Extract text from PDF with OCR fallback"""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            if page_num >= len(pdf.pages):
                return ""
            
            page = pdf.pages[page_num]
            text = page.extract_text()
            
            if text and len(text.strip()) > 50:
                return text
            else:
                # Fallback to OCR
                print(f"  [OCR] Using OCR for page {page_num + 1}")
                image = page.within_bbox((0, 0, page.width, page.height)).to_image(resolution=300)
                pil_image = image.original
                
                # Use pytesseract to get text
                ocr_text = pytesseract.image_to_string(pil_image, config='--psm 6')
                return ocr_text
                
    except Exception as e:
        print(f"  [ERROR] Error extracting text from page {page_num + 1}: {str(e)}")
        return ""

def parse_ordinal_date(date_str):
    """Parse dates with ordinal indicators (1st, 2nd, 3rd, etc.)"""
    if not date_str:
        return ""
    
    # Remove ordinal suffixes
    ordinal_pattern = r'(\d+)(st|nd|rd|th)'
    cleaned_date = re.sub(ordinal_pattern, r'\1', date_str)
    
    # Common date patterns for KRA notices
    date_patterns = [
        r'(\d{1,2})\s+(\w+)\s+(\d{4})',  # 15 August 2023
        r'(\w+)\s+(\d{1,2}),?\s+(\d{4})',  # August 15, 2023
        r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})',  # 15/08/2023 or 15-08-2023
        r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})',  # 2023/08/15
    ]
    
    for pattern in date_patterns:
        match = re.search(pattern, cleaned_date)
        if match:
            groups = match.groups()
            if len(groups) == 3:
                if groups[0].isdigit() and groups[1].isdigit():
                    # Numeric format
                    return f"{groups[0]}/{groups[1]}/{groups[2]}"
                elif groups[1].isdigit():
                    # Day Month Year
                    return f"{groups[0]} {groups[1]} {groups[2]}"
                else:
                    # Month Day Year
                    return f"{groups[1]} {groups[0]} {groups[2]}"
    
    return date_str.strip()

def extract_multi_year_amounts(text):
    """Extract tax amounts with year associations for multi-year computations"""
    amounts_with_years = []
    
    # Look for the Total Tax section
    total_tax_start = None
    lines = text.split('\n')
    
    for i, line in enumerate(lines):
        line_clean = line.strip()
        if 'Total Tax' in line_clean or 'TOTAL TAX' in line_clean:
            total_tax_start = i
            break
    
    if total_tax_start is None:
        # Fallback: look for any amount patterns
        amount_patterns = [
            r'(\d{4})\s+[^\d]*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
            r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s+.*?(\d{4})',
        ]
        
        for pattern in amount_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                groups = match.groups()
                if len(groups) == 2:
                    if groups[0].isdigit() and len(groups[0]) == 4:
                        year, amount = groups[0], groups[1]
                    elif groups[1].isdigit() and len(groups[1]) == 4:
                        amount, year = groups[0], groups[1]
                    else:
                        continue
                    
                    amounts_with_years.append((year, amount))
        
        if amounts_with_years:
            # Format as "Amount (Year1) | Amount (Year2)"
            formatted_amounts = [f"{amount} ({year})" for year, amount in amounts_with_years]
            return " | ".join(formatted_amounts)
        
        return ""
    
    # Process lines starting from Total Tax
    current_section = []
    for i in range(total_tax_start, min(total_tax_start + 10, len(lines))):
        line = lines[i].strip()
        if line:
            current_section.append(line)
    
    # Look for year and amount patterns in the Total Tax section
    section_text = ' '.join(current_section)
    
    # Multi-year pattern: year followed by amount
    year_amount_pattern = r'(\d{4})\s+(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)'
    matches = re.finditer(year_amount_pattern, section_text)
    
    for match in matches:
        year, amount = match.groups()
        amounts_with_years.append((year, amount))
    
    if amounts_with_years:
        # Format as "Amount (Year1) | Amount (Year2)"
        formatted_amounts = [f"{amount} ({year})" for year, amount in amounts_with_years]
        return " | ".join(formatted_amounts)
    
    # Single amount fallback
    amount_pattern = r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)'
    amount_match = re.search(amount_pattern, section_text)
    if amount_match:
        return amount_match.group(1)
    
    return ""

def extract_officer_info(text):
    """Extract officer name from contact information on second page"""
    if not text:
        return "N/A"
    
    # Comprehensive officer patterns
    officer_patterns = [
        # Standard contact patterns
        r'(?:Contact|For any enquiries contact|Please contact)\s*[:\-]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
        r'(?:Officer|Contact Officer|Tax Officer)\s*[:\-]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
        
        # Name followed by contact details
        r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\s*(?:\n|\r|\s)*(?:Tel|Phone|Mobile|Email|P\.?O\.?\s*Box)',
        
        # Direct name patterns
        r'([A-Z][A-Z]+\s+[A-Z][A-Z]+)',  # ALL CAPS names
        r'([A-Z][a-z]+\s+[A-Z][a-z]+\s+[A-Z][a-z]+)',  # Three part names
        
        # Names before phone/email
        r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)(?:\s+(?:Tel|Phone|Mobile|Email))',
        
        # Professional titles
        r'(?:Mr\.?|Ms\.?|Mrs\.?)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
    ]
    
    for pattern in officer_patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
        for match in matches:
            officer_name = match.group(1).strip()
            
            # Validate the name
            if (len(officer_name) > 6 and 
                len(officer_name.split()) >= 2 and
                not any(word.lower() in ['kenya', 'revenue', 'authority', 'tax', 'department', 'office', 'building', 'road', 'street', 'box', 'telephone', 'email', 'mobile'] for word in officer_name.split())):
                return officer_name
    
    return "N/A"

def parse_kra_tax_notice_pair(text1, text2, page1_num, page2_num):
    """Parse a pair of pages (notice + officer contact) from KRA tax notice"""
    if not text1 or len(text1.strip()) < 50:
        return None
    
    record = {
        'Date': '',
        'Notice': '',
        'Taxpayer Name': '',
        'PIN': '',
        'Pre Amount': '',
        'Final Amount': '',
        'Officer': 'N/A'
    }
    
    # Extract Date
    date_patterns = [
        r'Date\s*[:\-]?\s*(\d{1,2}(?:st|nd|rd|th)?\s+\w+\s+\d{4})',
        r'(\d{1,2}(?:st|nd|rd|th)?\s+\w+\s+\d{4})',
        r'Date.*?(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
    ]
    
    for pattern in date_patterns:
        match = re.search(pattern, text1, re.IGNORECASE)
        if match:
            record['Date'] = parse_ordinal_date(match.group(1))
            break
    
    # Extract Notice Number
    notice_patterns = [
        r'(?:Notice|Reference|Ref)[\s\w]*[:\-]\s*([A-Z0-9/\-]+)',
        r'([A-Z]{2,}\d{2,}[A-Z0-9/\-]*)',
        r'Notice\s+(?:No\.?|Number)\s*[:\-]?\s*([A-Z0-9/\-]+)',
    ]
    
    for pattern in notice_patterns:
        matches = re.finditer(pattern, text1, re.IGNORECASE)
        for match in matches:
            notice = match.group(1).strip()
            if len(notice) > 5 and any(c.isdigit() for c in notice):
                record['Notice'] = notice
                break
        if record['Notice']:
            break
    
    # Extract Taxpayer Name
    name_patterns = [
        r'(?:Name|Taxpayer)\s*[:\-]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        r'(?:Dear|To)\s+(?:Mr\.?|Ms\.?|Mrs\.?)?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        r'([A-Z][A-Z\s]+[A-Z])\s*(?:PIN|Tax|Assessment)',
    ]
    
    for pattern in name_patterns:
        match = re.search(pattern, text1, re.IGNORECASE)
        if match:
            name = match.group(1).strip()
            if len(name) > 3 and not any(word.lower() in ['kenya', 'revenue', 'authority', 'dear', 'sir', 'madam'] for word in name.split()):
                record['Taxpayer Name'] = name
                break
    
    # Extract PIN
    pin_patterns = [
        r'PIN[\s:]*([A-Z0-9]{11})',
        r'([A-Z]\d{9}[A-Z])',
        r'Tax\s+PIN[\s:]*([A-Z0-9]+)',
    ]
    
    for pattern in pin_patterns:
        match = re.search(pattern, text1, re.IGNORECASE)
        if match:
            record['PIN'] = match.group(1)
            break
    
    # Extract Amount (with multi-year support)
    record['Pre Amount'] = extract_multi_year_amounts(text1)
    
    # Extract Officer from second page
    if text2:
        record['Officer'] = extract_officer_info(text2)
    
    # Validation
    if record['Taxpayer Name'] or record['PIN'] or record['Notice']:
        return record
    
    return None

def process_all_pages_in_pairs():
    """Process all extracted text files in pairs"""
    text_dir = "all_extracted_text"
    
    if not os.path.exists(text_dir):
        print(f"[ERROR] Directory '{text_dir}' not found. Please run OCR extraction first.")
        return []
    
    # Get all text files and sort them
    text_files = [f for f in os.listdir(text_dir) if f.endswith('.txt')]
    text_files.sort(key=lambda x: int(re.findall(r'\d+', x)[0]) if re.findall(r'\d+', x) else 0)
    
    if not text_files:
        print(f"[ERROR] No text files found in '{text_dir}'. Please run OCR extraction first.")
        return []
    
    print(f"\n[INFO] Processing {len(text_files)} text files from OCR")
    records = []
    
    # Process in pairs (page 1 = notice, page 2 = officer contact)
    for i in range(0, len(text_files), 2):
        page1_file = text_files[i]
        page2_file = text_files[i + 1] if i + 1 < len(text_files) else None
        
        page1_num = i + 1
        page2_num = i + 2 if page2_file else None
        
        print(f"\n[PAIR] Processing pages {page1_num}-{page2_num if page2_num else 'None'}")
        
        # Read page 1 (notice)
        try:
            with open(os.path.join(text_dir, page1_file), 'r', encoding='utf-8') as f:
                text1 = f.read()
        except:
            with open(os.path.join(text_dir, page1_file), 'r', encoding='latin-1') as f:
                text1 = f.read()
        
        # Read page 2 (officer contact)
        text2 = ""
        if page2_file:
            try:
                with open(os.path.join(text_dir, page2_file), 'r', encoding='utf-8') as f:
                    text2 = f.read()
            except:
                with open(os.path.join(text_dir, page2_file), 'r', encoding='latin-1') as f:
                    text2 = f.read()
        
        # Parse the pair
        record = parse_kra_tax_notice_pair(text1, text2, page1_num, page2_num)
        
        if record:
            records.append(record)
            print(f"  [OK] Extracted: {record.get('Taxpayer Name', 'Unknown')} (PIN: {record.get('PIN', 'N/A')}) - Date: {record.get('Date', 'N/A')} - Officer: {record.get('Officer', 'N/A')}")
        else:
            print(f"  [WARN] No valid record found in pair {page1_num}-{page2_num if page2_num else 'None'}")
            # Debug: show why it failed
            if text1.strip():
                lines = [line.strip() for line in text1.split('\n') if line.strip()]
                print(f"    Sample content: {lines[0][:100] if lines else 'Empty'}...")
    
    return records

def save_to_excel(records):
    """Save records to Excel file"""
    if not records:
        print("[WARN] No records to save")
        return None
    
    df = pd.DataFrame(records)
    
    # Create timestamped filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"final_kra_tax_notices_{timestamp}.xlsx"
    
    # Save to Excel
    df.to_excel(output_file, index=False, engine='openpyxl')
    
    print(f"[SUCCESS] Saved {len(records)} records to: {output_file}")
    
    # Display summary
    print(f"\n[SUMMARY] Processing Complete")
    print(f"Records extracted: {len(records)}")
    
    # Show records with amounts
    records_with_amounts = len([r for r in records if r.get('Pre Amount')])
    print(f"Records with tax amounts: {records_with_amounts}")
    
    # Show unique officers
    officers = set([r.get('Officer', 'N/A') for r in records if r.get('Officer') != 'N/A'])
    print(f"Officers identified: {len(officers)}")
    
    # Show multi-year records
    multi_year_records = len([r for r in records if r.get('Pre Amount') and '|' in str(r.get('Pre Amount'))])
    print(f"Multi-year tax records: {multi_year_records}")
    
    return output_file

def main():
    """Main processing function"""
    print("\n[START] KRA Tax Notice Parser with Multi-Year Support")
    print("=" * 60)
    
    # Setup Tesseract
    if not setup_tesseract():
        return
    
    # Check for input.pdf
    if not os.path.exists("input.pdf"):
        print("[ERROR] input.pdf not found in current directory")
        return
    
    print("[INFO] Found input.pdf - Processing via OCR text files...")
    
    # Process all pages in pairs
    records = process_all_pages_in_pairs()
    
    if records:
        # Save to Excel
        output_file = save_to_excel(records)
        print(f"\n[SUCCESS] PROCESSING COMPLETE!")
        print(f"Output file: {output_file}")
        print(f"Total records: {len(records)}")
    else:
        print("\n[ERROR] No records extracted. Please check your PDF file.")

if __name__ == "__main__":
    main()
