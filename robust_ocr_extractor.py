# robust_ocr_extractor.py
import os
import sys
import re
import pandas as pd
from pathlib import Path

# Configure Tesseract path for Windows
try:
    import pytesseract
    # Find Tesseract installation
    tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    
    for path in tesseract_paths:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            print(f"✓ Found Tesseract at: {path}")
            break
    else:
        print("⚠ Tesseract not found in common locations")
        
    # Test Tesseract
    version = pytesseract.get_tesseract_version()
    print(f"✓ Tesseract version: {version}")
    TESSERACT_AVAILABLE = True
    
except Exception as e:
    print(f"⚠ Tesseract setup failed: {e}")
    TESSERACT_AVAILABLE = False

import pdfplumber
from PIL import Image
import io

def extract_and_ocr_pages(pdf_path, max_pages=None):
    """
    Extract text from PDF pages using OCR with page rendering
    """
    text_pages = []
    
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        pages_to_process = min(max_pages or total_pages, total_pages)
        
        print(f"Processing {pages_to_process} pages out of {total_pages}...")
        
        for page_num in range(pages_to_process):
            page = pdf.pages[page_num]
            print(f"\nProcessing page {page_num + 1}...")
            
            try:
                # Render page as image with higher resolution for better OCR
                print(f"  Rendering page {page_num + 1} as image...")
                page_image = page.to_image(resolution=300)  # High resolution for better OCR
                
                if page_image and page_image.original:
                    print(f"  ✓ Page {page_num + 1} rendered successfully")
                    
                    # Perform OCR
                    if TESSERACT_AVAILABLE:
                        print(f"  Performing OCR on page {page_num + 1}...")
                        text = pytesseract.image_to_string(
                            page_image.original, 
                            config='--psm 6 -l eng'  # Page segmentation mode 6, English language
                        )
                        
                        if text.strip():
                            print(f"  ✓ OCR extracted {len(text)} characters")
                            text_pages.append((page_num + 1, text))
                            
                            # Show sample of extracted text
                            sample = text[:200].replace('\n', ' ').strip()
                            print(f"  Sample: {sample}...")
                        else:
                            print(f"  ⚠ No text extracted from page {page_num + 1}")
                            text_pages.append((page_num + 1, ""))
                    else:
                        print(f"  ✗ Tesseract not available for OCR")
                        text_pages.append((page_num + 1, ""))
                        
                else:
                    print(f"  ✗ Failed to render page {page_num + 1}")
                    text_pages.append((page_num + 1, ""))
                    
            except Exception as e:
                print(f"  ✗ Error processing page {page_num + 1}: {e}")
                text_pages.append((page_num + 1, ""))
    
    return text_pages

def save_extracted_text(text_pages, output_dir):
    """
    Save all extracted text to files for inspection
    """
    debug_dir = os.path.join(output_dir, "extracted_text")
    os.makedirs(debug_dir, exist_ok=True)
    
    # Save individual page texts
    for page_num, text in text_pages:
        if text.strip():
            filename = os.path.join(debug_dir, f"page_{page_num:02d}.txt")
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"=== PAGE {page_num} ===\n\n")
                f.write(text)
            print(f"  Saved: page_{page_num:02d}.txt")
    
    # Save combined text
    combined_file = os.path.join(debug_dir, "all_pages_combined.txt")
    with open(combined_file, 'w', encoding='utf-8') as f:
        for page_num, text in text_pages:
            if text.strip():
                f.write(f"\n{'='*50}\n")
                f.write(f"PAGE {page_num}\n")
                f.write(f"{'='*50}\n\n")
                f.write(text)
                f.write("\n\n")
    
    print(f"✓ All extracted text saved to: {debug_dir}")
    return debug_dir

def smart_parse_records(text_pages):
    """
    Smart parsing of extracted text to find records
    """
    all_records = []
    all_text = ""
    
    # Combine all text for pattern analysis
    for page_num, text in text_pages:
        if text.strip():
            all_text += f"\n[PAGE {page_num}]\n" + text + "\n"
    
    if not all_text.strip():
        print("No text available for parsing")
        return []
    
    print(f"\nAnalyzing {len(all_text)} characters of extracted text...")
    
    # Split into lines and clean
    lines = [line.strip() for line in all_text.split('\n') if line.strip()]
    
    print(f"Found {len(lines)} non-empty lines")
    
    # Show first 10 lines for debugging
    print("\nFirst 10 lines of extracted text:")
    for i, line in enumerate(lines[:10], 1):
        print(f"  {i:2d}: {line}")
    
    # Look for common patterns and group related lines
    records = []
    current_record = {}
    
    # Enhanced pattern matching
    patterns = {
        'date': [
            r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
            r'\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b',
            r'\b\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\b',
        ],
        'pin': [
            r'\b\d{2,3}[-\s]?\d{2,3}[-\s]?\d{3,4}\b',
            r'PIN\s*:?\s*(\d+[-\s]?\d*[-\s]?\d*)',
        ],
        'amount': [
            r'\$\s*\d{1,3}(?:,\d{3})*(?:\.\d{2})?',
            r'\b\d{1,3}(?:,\d{3})*(?:\.\d{2})?\s*(?:USD|dollars?)?',
        ],
        'notice': [
            r'notice\s*(?:no|number|#)?\s*:?\s*([A-Z0-9-]+)',
        ]
    }
    
    for line in lines:
        line_lower = line.lower()
        
        # Check if this line contains a date (likely start of new record)
        found_date = False
        for date_pattern in patterns['date']:
            if re.search(date_pattern, line, re.IGNORECASE):
                # Save previous record if exists
                if current_record and any(v for v in current_record.values() if v):
                    records.append(current_record.copy())
                
                current_record = {'Date': line}
                found_date = True
                break
        
        if found_date:
            continue
        
        # Categorize other lines
        if 'notice' in line_lower:
            current_record['Notice'] = line
        elif any(word in line_lower for word in ['taxpayer', 'name', 'person', 'individual']):
            current_record['Taxpayer Name'] = line
        elif 'pin' in line_lower or any(re.search(p, line) for p in patterns['pin']):
            current_record['PIN'] = line
        elif 'officer' in line_lower:
            current_record['Officer'] = line
        elif any(word in line_lower for word in ['amount', 'total', 'due', 'balance', '$']):
            if 'pre' in line_lower or 'before' in line_lower or 'original' in line_lower:
                current_record['Pre Amount'] = line
            elif 'final' in line_lower or 'after' in line_lower or 'adjusted' in line_lower:
                current_record['Final Amount'] = line
            else:
                # Generic amount - use context
                if 'Pre Amount' not in current_record:
                    current_record['Pre Amount'] = line
                elif 'Final Amount' not in current_record:
                    current_record['Final Amount'] = line
    
    # Add the last record
    if current_record and any(v for v in current_record.values() if v):
        records.append(current_record)
    
    print(f"\n✓ Parsed {len(records)} records")
    
    # Show sample records
    if records:
        print("\nSample parsed records:")
        for i, record in enumerate(records[:3], 1):
            print(f"  Record {i}:")
            for key, value in record.items():
                if value:
                    print(f"    {key}: {value}")
    
    return records

def save_results(records, text_pages, output_dir):
    """
    Save final results to Excel
    """
    if not records:
        print("No records to save")
        return None
    
    # Ensure all records have required columns
    columns = ["Date", "Notice", "Taxpayer Name", "PIN", "Pre Amount", "Final Amount", "Officer"]
    
    for record in records:
        for col in columns:
            if col not in record:
                record[col] = ""
    
    # Create DataFrame
    df = pd.DataFrame(records, columns=columns)
    
    # Save to Excel
    output_file = os.path.join(output_dir, "extracted_data.xlsx")
    df.to_excel(output_file, index=False)
    
    print(f"✓ Saved {len(records)} records to: {output_file}")
    
    # Create summary
    summary_file = os.path.join(output_dir, "extraction_summary.txt")
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write("=== PDF DATA EXTRACTION SUMMARY ===\n\n")
        f.write(f"Total pages processed: {len(text_pages)}\n")
        f.write(f"Pages with text: {sum(1 for _, text in text_pages if text.strip())}\n")
        f.write(f"Total records found: {len(records)}\n\n")
        
        f.write("Records:\n")
        for i, record in enumerate(records, 1):
            f.write(f"\nRecord {i}:\n")
            for key, value in record.items():
                if value:
                    f.write(f"  {key}: {value}\n")
    
    print(f"✓ Summary saved to: {summary_file}")
    return output_file

def main():
    pdf_path = os.path.join(os.path.dirname(__file__), "input.pdf")
    output_dir = os.path.dirname(__file__)
    
    if not os.path.exists(pdf_path):
        print(f"❌ PDF file not found: {pdf_path}")
        return
    
    if not TESSERACT_AVAILABLE:
        print("❌ Tesseract OCR is not available. Cannot proceed with extraction.")
        return
    
    print("=== ROBUST PDF DATA EXTRACTION ===")
    print(f"Processing: {pdf_path}")
    
    # Process first 5 pages as a test
    print("\n1. Extracting text using OCR...")
    text_pages = extract_and_ocr_pages(pdf_path, max_pages=5)  # Start with 5 pages
    
    # Save extracted text for inspection
    print("\n2. Saving extracted text...")
    text_dir = save_extracted_text(text_pages, output_dir)
    
    # Parse records
    print("\n3. Parsing records...")
    records = smart_parse_records(text_pages)
    
    # Save results
    print("\n4. Saving results...")
    output_file = save_results(records, text_pages, output_dir)
    
    print(f"\n=== EXTRACTION COMPLETE ===")
    print(f"Processed: {len(text_pages)} pages")
    print(f"Records found: {len(records)}")
    if output_file:
        print(f"Output: {os.path.basename(output_file)}")
    print(f"Text files: {os.path.basename(text_dir)}/")
    
    if not records:
        print("\n⚠ No structured records found.")
        print("Check the extracted_text/ folder to see what text was extracted.")
        print("You may need to adjust the parsing patterns based on your document format.")

if __name__ == "__main__":
    main()
