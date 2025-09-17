# process_all_pages.py
import os
import sys
import re
import pandas as pd
from pathlib import Path

# Configure Tesseract path for Windows
try:
    import pytesseract
    tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    
    for path in tesseract_paths:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            break
    
    version = pytesseract.get_tesseract_version()
    print(f"✓ Tesseract version: {version}")
    TESSERACT_AVAILABLE = True
    
except Exception as e:
    print(f"⚠ Tesseract setup failed: {e}")
    TESSERACT_AVAILABLE = False

import pdfplumber

def extract_all_pages(pdf_path):
    """
    Extract text from ALL pages of the PDF using OCR
    """
    text_pages = []
    
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        print(f"Processing ALL {total_pages} pages...")
        
        for page_num in range(total_pages):
            page = pdf.pages[page_num]
            print(f"\nProcessing page {page_num + 1}/{total_pages}...")
            
            try:
                # Render page as image with high resolution
                page_image = page.to_image(resolution=300)
                
                if page_image and page_image.original:
                    # Perform OCR
                    if TESSERACT_AVAILABLE:
                        text = pytesseract.image_to_string(
                            page_image.original, 
                            config='--psm 6 -l eng'
                        )
                        
                        if text.strip():
                            print(f"  ✓ OCR extracted {len(text)} characters")
                            text_pages.append((page_num + 1, text))
                        else:
                            print(f"  ⚠ No text extracted")
                            text_pages.append((page_num + 1, ""))
                    else:
                        print(f"  ✗ Tesseract not available")
                        text_pages.append((page_num + 1, ""))
                        
                else:
                    print(f"  ✗ Failed to render page")
                    text_pages.append((page_num + 1, ""))
                    
            except Exception as e:
                print(f"  ✗ Error processing page {page_num + 1}: {e}")
                text_pages.append((page_num + 1, ""))
    
    return text_pages

def parse_kra_tax_notice(text, page_num):
    """
    Parse Kenya Revenue Authority tax notice text
    """
    if not text.strip():
        return None
        
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    record = {}
    
    # Extract Date
    date_patterns = [
        r'(\d{1,2}[A-Z]*\s+[A-Za-z]+,?\s+\d{4})',
        r'PIN:\s*[A-Z0-9]+\s+(\d{1,2}[A-Z]*\s+[A-Za-z]+,?\s+\d{4})',
    ]
    
    for line in lines:
        for pattern in date_patterns:
            date_match = re.search(pattern, line)
            if date_match:
                record['Date'] = date_match.group(1).strip()
                break
        if 'Date' in record:
            break
    
    # Extract PIN
    pin_pattern = r'PIN:\s*([A-Z0-9]+)'
    for line in lines:
        pin_match = re.search(pin_pattern, line, re.IGNORECASE)
        if pin_match:
            record['PIN'] = pin_match.group(1).strip()
            break
    
    # Extract Taxpayer Name (line after PIN)
    pin_line_idx = -1
    for i, line in enumerate(lines):
        if re.search(pin_pattern, line, re.IGNORECASE):
            pin_line_idx = i
            break
    
    if pin_line_idx >= 0 and pin_line_idx + 1 < len(lines):
        taxpayer_line = lines[pin_line_idx + 1]
        taxpayer_name = re.sub(r'^[,\s]*', '', taxpayer_line)
        taxpayer_name = re.sub(r'[,\s]*$', '', taxpayer_name)
        if taxpayer_name and not taxpayer_name.startswith('P. O.'):
            record['Taxpayer Name'] = taxpayer_name
    
    # Extract Notice
    for line in lines:
        if line.startswith('RE:'):
            notice_text = line.replace('RE:', '').strip()
            record['Notice'] = notice_text
            break
    
    # Extract amounts from computation
    pre_amount = ""
    final_amount = ""
    
    # Look for Corporate Tax amounts
    for line in lines:
        if 'Corporate Tax' in line or 'Tax(30%)' in line:
            numbers = re.findall(r'[\d,]+\.?\d*', line)
            if numbers:
                pre_amount = numbers[-1]
    
    # Look for final amounts (last line with two amounts)
    for line in lines:
        if re.match(r'^\s*[\d,]+\.?\d+\s*\|\s*[\d,]+\.?\d+\s*$', line):
            numbers = re.findall(r'[\d,]+\.?\d*', line)
            if len(numbers) >= 2:
                final_amount = numbers[-1]
    
    if pre_amount:
        record['Pre Amount'] = pre_amount
    if final_amount:
        record['Final Amount'] = final_amount
    
    # Look for officer information
    for line in lines:
        officer_match = re.search(r'([A-Z][a-z]+\s+[A-Z][a-z]+)\s+on\s+phone', line)
        if officer_match:
            record['Officer'] = officer_match.group(1)
            break
    
    record['Source Page'] = page_num
    
    # Only return record if it has essential information
    if record.get('PIN') or record.get('Taxpayer Name'):
        return record
    return None

def save_all_extracted_text(text_pages, output_dir):
    """
    Save all extracted text to files
    """
    debug_dir = os.path.join(output_dir, "all_extracted_text")
    os.makedirs(debug_dir, exist_ok=True)
    
    for page_num, text in text_pages:
        if text.strip():
            filename = os.path.join(debug_dir, f"page_{page_num:02d}.txt")
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"=== PAGE {page_num} ===\n\n")
                f.write(text)
    
    print(f"✓ All text saved to: {debug_dir}")
    return debug_dir

def main():
    pdf_path = os.path.join(os.path.dirname(__file__), "input.pdf")
    output_dir = os.path.dirname(__file__)
    
    if not os.path.exists(pdf_path):
        print(f"❌ PDF file not found: {pdf_path}")
        return
    
    if not TESSERACT_AVAILABLE:
        print("❌ Tesseract OCR is not available")
        return
    
    print("=== PROCESSING ALL 28 PAGES ===")
    
    # Extract text from all pages
    print("\n1. Extracting text from all pages...")
    text_pages = extract_all_pages(pdf_path)
    
    # Save all extracted text
    print("\n2. Saving extracted text...")
    save_all_extracted_text(text_pages, output_dir)
    
    # Parse all records
    print("\n3. Parsing all records...")
    all_records = []
    
    for page_num, text in text_pages:
        if text.strip():
            record = parse_kra_tax_notice(text, page_num)
            if record:
                all_records.append(record)
                print(f"  ✓ Page {page_num}: {record.get('Taxpayer Name', 'Unknown')} (PIN: {record.get('PIN', 'N/A')})")
            else:
                print(f"  ⚠ Page {page_num}: No valid record found")
        else:
            print(f"  ⚠ Page {page_num}: No text extracted")
    
    # Save final results
    print("\n4. Saving final results...")
    if all_records:
        columns = ["Date", "Notice", "Taxpayer Name", "PIN", "Pre Amount", "Final Amount", "Officer", "Source Page"]
        
        for record in all_records:
            for col in columns:
                if col not in record:
                    record[col] = ""
        
        df = pd.DataFrame(all_records, columns=columns)
        output_file = os.path.join(output_dir, "complete_kra_tax_notices.xlsx")
        df.to_excel(output_file, index=False)
        
        print(f"✅ EXTRACTION COMPLETE!")
        print(f"Total pages processed: {len(text_pages)}")
        print(f"Valid records found: {len(all_records)}")
        print(f"Output file: {os.path.basename(output_file)}")
        
        # Show summary
        print(f"\n📊 SUMMARY OF EXTRACTED RECORDS:")
        print(f"{'='*60}")
        for i, record in enumerate(all_records, 1):
            print(f"{i:2d}. {record.get('Taxpayer Name', 'N/A'):<35} PIN: {record.get('PIN', 'N/A'):<12} Page: {record.get('Source Page', 'N/A')}")
    
    else:
        print("❌ No valid records found in the entire PDF")

if __name__ == "__main__":
    main()
