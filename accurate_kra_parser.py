#!/usr/bin/env python3
"""
ACCURATE KRA Tax Notice Parser
Precision extraction based on actual document structure analysis
"""

import pdfplumber
import pandas as pd
import re
import os
from datetime import datetime
import pytesseract
from PIL import Image

def setup_tesseract():
    """Configure Tesseract OCR settings"""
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

def extract_date_accurate(text):
    """Extract date with high accuracy - looking for specific patterns"""
    if not text:
        return ""
    
    # Pattern 1: "15TH September, 2025" or "15'H September, 2025"
    date_pattern1 = r'(\d{1,2})(?:ST|ND|RD|TH|\'H)\s+(\w+),?\s+(\d{4})'
    match = re.search(date_pattern1, text, re.IGNORECASE)
    if match:
        day, month, year = match.groups()
        return f"{day} {month} {year}"
    
    # Pattern 2: Standard date formats
    date_pattern2 = r'(\d{1,2})\s+(\w+)\s+(\d{4})'
    match = re.search(date_pattern2, text, re.IGNORECASE)
    if match:
        day, month, year = match.groups()
        return f"{day} {month} {year}"
    
    return ""

def extract_pin_accurate(text):
    """Extract PIN with exact format validation"""
    if not text:
        return ""
    
    # PIN patterns: exactly 11 characters, format like "Ao11326131F" or "P051749665D"
    pin_patterns = [
        r'PIN:\s*([A-Za-z]\d{9}[A-Za-z])',  # Standard format
        r'PIN:\s*([A-Za-z][a-z0-9]{9}[A-Za-z])',  # Variant format
        r'([A-Za-z]\d{9}[A-Za-z])',  # Standalone PIN
    ]
    
    for pattern in pin_patterns:
        match = re.search(pattern, text)
        if match:
            pin = match.group(1)
            if len(pin) == 11:  # Validate exact length
                return pin
    
    return ""

def extract_notice_accurate(text):
    """Extract notice number - typically appears in RE: section"""
    if not text:
        return ""
    
    # Pattern 1: Look for RE: section with notice details
    re_pattern = r'RE:\s*([^.]+(?:SECTION\s+\d+[^.]*)?)'
    match = re.search(re_pattern, text, re.IGNORECASE | re.MULTILINE)
    if match:
        notice = match.group(1).strip()
        # Clean up extra whitespace and newlines
        notice = re.sub(r'\s+', ' ', notice)
        if len(notice) > 20:  # Meaningful notice
            return notice
    
    # Pattern 2: Look for specific notice numbers/references
    notice_patterns = [
        r'NOTICE\s*(?:NO\.?|NUMBER)\s*[:\-]?\s*([A-Z0-9/\-]+)',
        r'Reference\s*[:\-]?\s*([A-Z0-9/\-]+)',
        r'Ref\s*[:\-]?\s*([A-Z0-9/\-]+)',
    ]
    
    for pattern in notice_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            notice = match.group(1).strip()
            if len(notice) > 5:
                return notice
    
    return ""

def extract_taxpayer_name_accurate(text):
    """Extract taxpayer name with precision"""
    if not text:
        return ""
    
    lines = text.split('\n')
    
    # Look for the name after PIN line
    for i, line in enumerate(lines):
        if 'PIN:' in line:
            # The name is typically 1-2 lines after the PIN line
            for j in range(i + 1, min(i + 4, len(lines))):
                if j < len(lines):
                    potential_name = lines[j].strip()
                    
                    # Clean up and validate
                    if potential_name and not potential_name.startswith('P.') and len(potential_name) > 3:
                        # Remove trailing commas and periods
                        name = re.sub(r'[,\.]+$', '', potential_name)
                        
                        # Skip lines that are clearly not names
                        skip_words = ['box', 'ravine', 'eldama', 'dear', 'sir', 'madam', 'procedures']
                        if not any(word.lower() in name.lower() for word in skip_words):
                            # Must be a reasonable name (letters, spaces, maybe LTD/LIMITED)
                            if re.match(r'^[A-Z][A-Z\s&\-\'\.]*(?:LTD|LIMITED|COMPANY)?[,\.]?$', name, re.IGNORECASE):
                                return name.strip()
    
    return ""

def extract_amount_accurate(text):
    """Extract tax amount from computation table"""
    if not text:
        return ""
    
    lines = text.split('\n')
    amounts_found = []
    
    # Look for computation table after "computation below:"
    in_computation = False
    current_year = None
    
    for line in lines:
        line_clean = line.strip()
        
        # Start of computation table
        if 'computation below' in line_clean.lower():
            in_computation = True
            continue
        
        if in_computation and line_clean:
            # Look for year patterns first
            year_match = re.search(r'Year.*?(\d{4})', line_clean)
            if year_match:
                current_year = year_match.group(1)
                continue
            
            # Look for specific computation lines with amounts
            # Pattern: "Corporate Tax(30%)" followed by amount
            corporate_tax_match = re.search(r'Corporate Tax.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)', line_clean)
            if corporate_tax_match and current_year:
                amount = corporate_tax_match.group(1)
                amounts_found.append(f"{amount} ({current_year})")
                continue
            
            # Pattern: Total amount at end
            total_match = re.search(r'^(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*$', line_clean)
            if total_match and current_year:
                amount = total_match.group(1)
                if float(amount.replace(',', '')) > 1000:  # Significant amount
                    amounts_found.append(f"{amount} ({current_year})")
    
    # Also look for standalone amounts in specific contexts
    if not amounts_found:
        # Pattern: Large amounts that could be tax amounts
        amount_matches = re.finditer(r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)', text)
        for match in amount_matches:
            amount_str = match.group(1)
            amount_val = float(amount_str.replace(',', ''))
            if amount_val > 10000:  # Substantial tax amount
                amounts_found.append(amount_str)
    
    if amounts_found:
        # Remove duplicates and join
        unique_amounts = list(dict.fromkeys(amounts_found))
        return " | ".join(unique_amounts[:3])  # Limit to first 3
    
    return ""

def extract_officer_accurate(text):
    """Extract officer name after 'do not hesitate to contact' phrase"""
    if not text:
        return "N/A"
    
    # Look for the exact pattern: "please do not hesitate to contact [NAME]"
    officer_patterns = [
        r'please do not hesitate to contact\s+([A-Z][a-z]+\s+[A-Z][a-z]+)',
        r'do not hesitate to contact\s+([A-Z][a-z]+\s+[A-Z][a-z]+)',
        r'hesitate to contact\s+([A-Z][a-z]+\s+[A-Z][a-z]+)',
        r'contact\s+([A-Z][a-z]+\s+[A-Z][a-z]+)\s+on\s+phone',
    ]
    
    for pattern in officer_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            officer_name = match.group(1).strip()
            # Validate it's a proper name
            if len(officer_name.split()) >= 2 and all(word.isalpha() for word in officer_name.split()):
                return officer_name
    
    return "N/A"

def parse_kra_notice_pair_accurate(text1, text2, page1_num, page2_num):
    """Parse KRA notice pair with high accuracy"""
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
    
    # Extract from page 1 (notice)
    record['Date'] = extract_date_accurate(text1)
    record['Notice'] = extract_notice_accurate(text1)
    record['Taxpayer Name'] = extract_taxpayer_name_accurate(text1)
    record['PIN'] = extract_pin_accurate(text1)
    record['Pre Amount'] = extract_amount_accurate(text1)
    
    # Extract officer from page 2 (contact info)
    if text2:
        record['Officer'] = extract_officer_accurate(text2)
    
    # Final validation
    if record['PIN'] or record['Taxpayer Name']:
        return record
    
    return None

def process_all_pages_accurate():
    """Process all pages with accurate extraction"""
    text_dir = "all_extracted_text"
    
    if not os.path.exists(text_dir):
        print(f"[ERROR] Directory '{text_dir}' not found.")
        return []
    
    text_files = [f for f in os.listdir(text_dir) if f.endswith('.txt')]
    text_files.sort(key=lambda x: int(re.findall(r'\d+', x)[0]) if re.findall(r'\d+', x) else 0)
    
    if not text_files:
        print(f"[ERROR] No text files found in '{text_dir}'.")
        return []
    
    print(f"\n[INFO] Processing {len(text_files)} text files with ACCURATE extraction")
    records = []
    
    # Process in pairs
    for i in range(0, len(text_files), 2):
        page1_file = text_files[i]
        page2_file = text_files[i + 1] if i + 1 < len(text_files) else None
        
        page1_num = i + 1
        page2_num = i + 2 if page2_file else None
        
        print(f"\n[PAIR] Processing pages {page1_num}-{page2_num if page2_num else 'None'}")
        
        # Read page 1
        try:
            with open(os.path.join(text_dir, page1_file), 'r', encoding='utf-8') as f:
                text1 = f.read()
        except:
            with open(os.path.join(text_dir, page1_file), 'r', encoding='latin-1') as f:
                text1 = f.read()
        
        # Read page 2
        text2 = ""
        if page2_file:
            try:
                with open(os.path.join(text_dir, page2_file), 'r', encoding='utf-8') as f:
                    text2 = f.read()
            except:
                with open(os.path.join(text_dir, page2_file), 'r', encoding='latin-1') as f:
                    text2 = f.read()
        
        # Parse with accurate extraction
        record = parse_kra_notice_pair_accurate(text1, text2, page1_num, page2_num)
        
        if record:
            records.append(record)
            print(f"  [SUCCESS] {record.get('Taxpayer Name', 'Unknown')}")
            print(f"    PIN: {record.get('PIN', 'N/A')}")
            print(f"    Date: {record.get('Date', 'N/A')}")
            print(f"    Notice: {record.get('Notice', 'N/A')}")
            print(f"    Amount: {record.get('Pre Amount', 'N/A')}")
            print(f"    Officer: {record.get('Officer', 'N/A')}")
        else:
            print(f"  [SKIP] No valid record found")
    
    return records

def save_accurate_results(records):
    """Save accurate results to Excel"""
    if not records:
        print("[WARN] No records to save")
        return None
    
    df = pd.DataFrame(records)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"ACCURATE_KRA_extraction_{timestamp}.xlsx"
    
    df.to_excel(output_file, index=False, engine='openpyxl')
    
    print(f"\n[SUCCESS] Saved {len(records)} ACCURATE records to: {output_file}")
    
    # Display accuracy summary
    print(f"\n[ACCURACY SUMMARY]")
    print(f"Total records: {len(records)}")
    print(f"Records with dates: {len([r for r in records if r.get('Date')])}")
    print(f"Records with PINs: {len([r for r in records if r.get('PIN')])}")
    print(f"Records with names: {len([r for r in records if r.get('Taxpayer Name')])}")
    print(f"Records with notices: {len([r for r in records if r.get('Notice')])}")
    print(f"Records with amounts: {len([r for r in records if r.get('Pre Amount')])}")
    print(f"Records with officers: {len([r for r in records if r.get('Officer') != 'N/A'])}")
    
    return output_file

def main():
    """Main accurate processing function"""
    print("\n[START] ACCURATE KRA Tax Notice Parser")
    print("=" * 60)
    
    # Setup Tesseract
    if not setup_tesseract():
        return
    
    # Check for input.pdf
    if not os.path.exists("input.pdf"):
        print("[ERROR] input.pdf not found in current directory")
        return
    
    print("[INFO] Processing with ACCURATE extraction patterns...")
    
    # Process all pages with accuracy
    records = process_all_pages_accurate()
    
    if records:
        output_file = save_accurate_results(records)
        print(f"\n[COMPLETE] ACCURATE extraction finished!")
        print(f"Output file: {output_file}")
    else:
        print("\n[ERROR] No accurate records extracted.")

if __name__ == "__main__":
    main()
