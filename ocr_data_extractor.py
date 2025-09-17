# ocr_data_extractor.py
import os
import sys
import re
import pandas as pd
from pathlib import Path

# Configure Tesseract path for Windows
try:
    import pytesseract
    # Common Windows installation paths for Tesseract
    tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Users\{}\AppData\Local\Tesseract-OCR\tesseract.exe".format(os.getenv('USERNAME')),
    ]
    
    for path in tesseract_paths:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            print(f"✓ Found Tesseract at: {path}")
            break
    else:
        print("⚠ Tesseract not found in common locations")
except ImportError:
    print("⚠ pytesseract not installed")

try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False
    print("⚠ pdf2image not available - will try alternative method")

import pdfplumber
from PIL import Image
import io

def extract_images_from_pdf(pdf_path):
    """
    Extract images from PDF using pdfplumber as fallback
    """
    images = []
    print(f"Extracting images from PDF...")
    
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            print(f"Processing page {page_num}...")
            
            # Try to get the image objects from the page
            page_images = page.images
            if page_images:
                for img_obj in page_images:
                    try:
                        # Extract image data
                        image = page.within_bbox(img_obj['bbox']).to_image()
                        if image:
                            # Convert to PIL Image
                            pil_image = image.original
                            images.append((page_num, pil_image))
                            print(f"  ✓ Extracted image from page {page_num}")
                            break  # Usually one main image per page
                    except Exception as e:
                        print(f"  ✗ Error extracting image from page {page_num}: {e}")
            
            # Alternative method: render the entire page as image
            if not page_images:
                try:
                    page_image = page.to_image(resolution=200)
                    if page_image:
                        images.append((page_num, page_image.original))
                        print(f"  ✓ Rendered page {page_num} as image")
                except Exception as e:
                    print(f"  ✗ Error rendering page {page_num}: {e}")
    
    return images

def ocr_image(image, page_num):
    """
    Perform OCR on a single image
    """
    try:
        # Use pytesseract to extract text
        text = pytesseract.image_to_string(image, config='--psm 6')
        if text.strip():
            print(f"  ✓ OCR extracted {len(text)} characters from page {page_num}")
            return text
        else:
            print(f"  ⚠ No text extracted from page {page_num}")
            return ""
    except Exception as e:
        print(f"  ✗ OCR failed for page {page_num}: {e}")
        return ""

def parse_extracted_text(text_pages):
    """
    Parse the extracted text to find structured records
    """
    all_records = []
    
    for page_num, text in text_pages:
        if not text.strip():
            continue
            
        print(f"\nParsing page {page_num}...")
        records = parse_page_text(text, page_num)
        all_records.extend(records)
    
    return all_records

def parse_page_text(text, page_num):
    """
    Parse text from a single page to extract records
    """
    records = []
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    print(f"  Found {len(lines)} text lines")
    
    # Show first few lines for debugging
    if lines:
        print(f"  Sample lines:")
        for i, line in enumerate(lines[:5]):
            print(f"    {i+1}: {line}")
    
    # Look for patterns that indicate records
    current_record = {}
    
    # Common date patterns
    date_patterns = [
        r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
        r'\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b',
        r'\b\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}\b',
    ]
    
    # PIN patterns (adjust based on your format)
    pin_patterns = [
        r'\b\d{2,3}[-\s]?\d{2,3}[-\s]?\d{3,4}\b',
        r'\bPIN\s*:?\s*(\d+[-\s]?\d*[-\s]?\d*)\b',
    ]
    
    # Amount patterns
    amount_patterns = [
        r'\$\s*\d{1,3}(?:,\d{3})*(?:\.\d{2})?',
        r'\b\d{1,3}(?:,\d{3})*(?:\.\d{2})?\s*(?:USD|dollars?|₹|INR)?\b',
    ]
    
    for line in lines:
        line_lower = line.lower()
        
        # Look for dates
        for pattern in date_patterns:
            if re.search(pattern, line, re.IGNORECASE):
                if current_record:  # Save previous record
                    records.append(current_record.copy())
                current_record = {'Date': line, 'Page': page_num}
                break
        
        # Look for specific field indicators
        if 'notice' in line_lower:
            current_record['Notice'] = line
        elif any(word in line_lower for word in ['taxpayer', 'name', 'person']):
            current_record['Taxpayer Name'] = line
        elif 'pin' in line_lower or any(re.search(p, line) for p in pin_patterns):
            current_record['PIN'] = line
        elif 'officer' in line_lower:
            current_record['Officer'] = line
        elif any(word in line_lower for word in ['amount', 'total', 'due', 'balance']):
            if 'pre' in line_lower or 'before' in line_lower:
                current_record['Pre Amount'] = line
            elif 'final' in line_lower or 'after' in line_lower:
                current_record['Final Amount'] = line
            else:
                # Generic amount - try to determine context
                if 'Pre Amount' not in current_record:
                    current_record['Pre Amount'] = line
                else:
                    current_record['Final Amount'] = line
    
    # Don't forget the last record
    if current_record:
        records.append(current_record)
    
    print(f"  ✓ Found {len(records)} potential records")
    return records

def save_debug_info(text_pages, output_dir):
    """
    Save extracted text for debugging
    """
    debug_dir = os.path.join(output_dir, "debug_text")
    os.makedirs(debug_dir, exist_ok=True)
    
    for page_num, text in text_pages:
        if text.strip():
            debug_file = os.path.join(debug_dir, f"page_{page_num:02d}_text.txt")
            with open(debug_file, 'w', encoding='utf-8') as f:
                f.write(f"=== PAGE {page_num} EXTRACTED TEXT ===\n\n")
                f.write(text)
    
    print(f"✓ Debug text files saved to: {debug_dir}")

def save_to_excel(records, output_path):
    """
    Save records to Excel with proper formatting
    """
    if not records:
        print("No records to save")
        return
    
    # Ensure all records have the required columns
    columns = ["Date", "Notice", "Taxpayer Name", "PIN", "Pre Amount", "Final Amount", "Officer", "Page"]
    
    for record in records:
        for col in columns:
            if col not in record:
                record[col] = ""
    
    df = pd.DataFrame(records, columns=columns)
    df.to_excel(output_path, index=False)
    print(f"✓ Saved {len(records)} records to: {output_path}")

def main():
    pdf_path = os.path.join(os.path.dirname(__file__), "input.pdf")
    output_dir = os.path.dirname(__file__)
    
    if not os.path.exists(pdf_path):
        print(f"❌ PDF file not found: {pdf_path}")
        return
    
    print("=== AUTOMATED PDF DATA EXTRACTION ===")
    print(f"Processing: {pdf_path}")
    
    # Step 1: Extract images from PDF
    print("\n1. Extracting images from PDF...")
    images = extract_images_from_pdf(pdf_path)
    
    if not images:
        print("❌ No images extracted from PDF")
        return
    
    print(f"✓ Extracted {len(images)} images")
    
    # Step 2: Perform OCR on images
    print("\n2. Performing OCR on images...")
    text_pages = []
    
    for page_num, image in images:
        text = ocr_image(image, page_num)
        text_pages.append((page_num, text))
    
    # Step 3: Save debug information
    print("\n3. Saving debug information...")
    save_debug_info(text_pages, output_dir)
    
    # Step 4: Parse extracted text
    print("\n4. Parsing extracted text...")
    records = parse_extracted_text(text_pages)
    
    # Step 5: Save to Excel
    print("\n5. Saving results...")
    output_excel = os.path.join(output_dir, "extracted_data.xlsx")
    save_to_excel(records, output_excel)
    
    print(f"\n=== EXTRACTION COMPLETE ===")
    print(f"Total records found: {len(records)}")
    print(f"Output file: extracted_data.xlsx")
    print(f"Debug files: debug_text/ folder")
    
    # Show sample records
    if records:
        print(f"\nSample records:")
        for i, record in enumerate(records[:3], 1):
            print(f"  Record {i}: {record}")

if __name__ == "__main__":
    main()
