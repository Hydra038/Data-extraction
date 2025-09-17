# data_extractor_ocr.py
import pdfplumber
import pandas as pd
import re
import os
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    import pytesseract
    from pdf2image import convert_from_path
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

def extract_text_from_pdf(pdf_path):
    """
    Extracts text from each page of the PDF using pdfplumber first,
    then falls back to OCR if no text is found.
    Returns a list of page texts.
    """
    pages_text = []
    
    # First try pdfplumber
    try:
        with pdfplumber.open(pdf_path) as pdf:
            print(f"PDF has {len(pdf.pages)} pages")
            for i, page in enumerate(pdf.pages, 1):
                text = page.extract_text()
                if text and text.strip():
                    print(f"Page {i}: {len(text)} characters extracted with pdfplumber")
                    pages_text.append(text)
                else:
                    pages_text.append("")  # Empty for now, will try OCR
    except Exception as e:
        print(f"Error with pdfplumber: {e}")
        pages_text = [""] * get_pdf_page_count(pdf_path)
    
    # If no text found and OCR is available, try OCR
    if not any(pages_text) and OCR_AVAILABLE:
        print("No text found with standard extraction. Trying OCR...")
        try:
            # Convert PDF to images
            images = convert_from_path(pdf_path)
            pages_text = []
            
            for i, image in enumerate(images, 1):
                print(f"Processing page {i} with OCR...")
                # Use OCR to extract text from image
                text = pytesseract.image_to_string(image)
                if text and text.strip():
                    print(f"Page {i}: {len(text)} characters extracted with OCR")
                    pages_text.append(text)
                else:
                    print(f"Page {i}: No text extracted with OCR")
                    pages_text.append("")
                    
        except Exception as e:
            print(f"OCR error: {e}")
            print("Note: Make sure Tesseract is installed on your system")
            print("Download from: https://github.com/UB-Mannheim/tesseract/wiki")
    
    elif not any(pages_text):
        print("No text extraction method worked. The PDF might be corrupted or protected.")
    
    return pages_text

def get_pdf_page_count(pdf_path):
    """Get the number of pages in a PDF"""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            return len(pdf.pages)
    except:
        return 0

def parse_records(page_text):
    """
    Parses the text of a PDF page into structured records.
    This function will need to be customized based on your actual PDF format.
    """
    records = []
    
    # First, let's try a more flexible approach to find structured data
    lines = page_text.split('\n')
    lines = [line.strip() for line in lines if line.strip()]
    
    # Look for common patterns that might indicate the start of a record
    # You'll need to adjust these patterns based on your actual PDF content
    
    # Example patterns to look for:
    date_patterns = [
        r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',  # MM/DD/YYYY or MM-DD-YYYY
        r'\d{4}[/-]\d{1,2}[/-]\d{1,2}',    # YYYY/MM/DD or YYYY-MM-DD
    ]
    
    # Simple record extraction - you'll need to customize this
    current_record = {}
    
    for line in lines:
        # Look for date patterns
        for pattern in date_patterns:
            if re.search(pattern, line):
                # If we found a date and already have a record, save it
                if current_record:
                    records.append(current_record.copy())
                    current_record = {}
                current_record['Date'] = line
                break
        
        # Look for other fields (customize based on your PDF)
        if 'notice' in line.lower():
            current_record['Notice'] = line
        elif 'taxpayer' in line.lower() or 'name' in line.lower():
            current_record['Taxpayer Name'] = line
        elif 'pin' in line.lower():
            current_record['PIN'] = line
        elif 'amount' in line.lower():
            if 'pre' in line.lower():
                current_record['Pre Amount'] = line
            elif 'final' in line.lower():
                current_record['Final Amount'] = line
        elif 'officer' in line.lower():
            current_record['Officer'] = line
    
    # Don't forget the last record
    if current_record:
        records.append(current_record)
    
    return records

def save_records_to_excel(records, output_path):
    """
    Saves a list of record dicts to an Excel file using pandas.
    """
    # Ensure all records have the same columns
    columns = ["Date", "Notice", "Taxpayer Name", "PIN", "Pre Amount", "Final Amount", "Officer"]
    
    # Fill missing fields with empty strings
    for record in records:
        for col in columns:
            if col not in record:
                record[col] = ""
    
    df = pd.DataFrame(records, columns=columns)
    df.to_excel(output_path, index=False)

def main():
    pdf_filename = "input.pdf"  # Change as needed
    pdf_path = os.path.join(os.path.dirname(__file__), pdf_filename)
    output_path = os.path.join(os.path.dirname(__file__), "output.xlsx")

    if not os.path.exists(pdf_path):
        print(f"PDF file not found: {pdf_path}")
        return

    if not OCR_AVAILABLE:
        print("Warning: OCR libraries not available. Only text-based PDFs can be processed.")
        print("To enable OCR, install: pip install pytesseract pdf2image")

    print(f"Extracting text from {pdf_path}...")
    pages_text = extract_text_from_pdf(pdf_path)
    
    # Debug: Show extracted text to understand the format
    print("\n=== EXTRACTED TEXT FROM PDF ===")
    for i, page_text in enumerate(pages_text, 1):
        if page_text and page_text.strip():
            print(f"\n--- Page {i} ---")
            print(page_text[:500] + ("..." if len(page_text) > 500 else ""))  # Show first 500 chars
            print("-" * 50)
    
    all_records = []
    for page_text in pages_text:
        if page_text and page_text.strip():
            records = parse_records(page_text)
            all_records.extend(records)
    
    if not all_records:
        print("No records found in PDF.")
        print("Please check the extracted text above and adjust the parsing logic.")
        return
    
    print(f"Found {len(all_records)} records")
    for i, record in enumerate(all_records, 1):
        print(f"Record {i}: {record}")
    
    print(f"Saving {len(all_records)} records to {output_path}...")
    save_records_to_excel(all_records, output_path)
    print("Done.")

if __name__ == "__main__":
    main()
