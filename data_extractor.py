# data_extractor.py
import pdfplumber
import pandas as pd
import re
import os
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

def extract_text_from_pdf(pdf_path):
    """
    Extracts text from each page of the PDF using pdfplumber.
    Returns a list of page texts.
    """
    pages_text = []
    try:
        with pdfplumber.open(pdf_path) as pdf:
            print(f"PDF has {len(pdf.pages)} pages")
            for i, page in enumerate(pdf.pages, 1):
                text = page.extract_text()
                if text:
                    print(f"Page {i}: {len(text)} characters extracted")
                    pages_text.append(text)
                else:
                    print(f"Page {i}: No text extracted (might be image-based)")
                    # Try alternative extraction
                    try:
                        # Check if there are any characters/objects on the page
                        chars = page.chars
                        if chars:
                            print(f"Page {i}: Found {len(chars)} character objects")
                        else:
                            print(f"Page {i}: No character objects found")
                    except:
                        pass
    except Exception as e:
        print(f"Error with pdfplumber: {e}")
        # Fallback to PyPDF2
        if PyPDF2:
            print("Trying with PyPDF2...")
            try:
                with open(pdf_path, 'rb') as file:
                    reader = PyPDF2.PdfReader(file)
                    for i, page in enumerate(reader.pages, 1):
                        text = page.extract_text()
                        if text:
                            print(f"Page {i}: {len(text)} characters extracted with PyPDF2")
                            pages_text.append(text)
                        else:
                            print(f"Page {i}: No text extracted with PyPDF2")
            except Exception as e2:
                print(f"Error with PyPDF2: {e2}")
    
    return pages_text

def parse_records(page_text):
    """
    Parses the text of a PDF page into structured records.
    Returns a list of dicts for each record found.
    """
    # Example regex patterns (adjust as needed for your PDF format)
    record_pattern = re.compile(
        r"Date:\s*(?P<Date>.*?)\s*"
        r"Notice:\s*(?P<Notice>.*?)\s*"
        r"Taxpayer Name:\s*(?P<TaxpayerName>.*?)\s*"
        r"PIN:\s*(?P<PIN>.*?)\s*"
        r"Pre Amount:\s*(?P<PreAmount>.*?)\s*"
        r"Final Amount:\s*(?P<FinalAmount>.*?)\s*"
        r"Officer:\s*(?P<Officer>.*?)\s*(?=Date:|$)",
        re.DOTALL
    )
    records = []
    for match in record_pattern.finditer(page_text):
        record = {
            "Date": match.group("Date").strip(),
            "Notice": match.group("Notice").strip(),
            "Taxpayer Name": match.group("TaxpayerName").strip(),
            "PIN": match.group("PIN").strip(),
            "Pre Amount": match.group("PreAmount").strip(),
            "Final Amount": match.group("FinalAmount").strip(),
            "Officer": match.group("Officer").strip(),
        }
        records.append(record)
    return records

def save_records_to_excel(records, output_path):
    """
    Saves a list of record dicts to an Excel file using pandas.
    """
    df = pd.DataFrame(records)
    df.to_excel(output_path, index=False)

def main():
    pdf_filename = "input.pdf"  # Change as needed
    pdf_path = os.path.join(os.path.dirname(__file__), pdf_filename)
    output_path = os.path.join(os.path.dirname(__file__), "output.xlsx")

    if not os.path.exists(pdf_path):
        print(f"PDF file not found: {pdf_path}")
        return

    print(f"Extracting text from {pdf_path}...")
    pages_text = extract_text_from_pdf(pdf_path)
    
    # Debug: Show extracted text to understand the format
    print("\n=== EXTRACTED TEXT FROM PDF ===")
    for i, page_text in enumerate(pages_text, 1):
        if page_text:
            print(f"\n--- Page {i} ---")
            print(page_text)
            print("-" * 50)
    
    all_records = []
    for page_text in pages_text:
        if page_text:
            records = parse_records(page_text)
            all_records.extend(records)
    if not all_records:
        print("No records found in PDF.")
        print("Please check the extracted text above and adjust the parsing logic.")
        return
    print(f"Saving {len(all_records)} records to {output_path}...")
    save_records_to_excel(all_records, output_path)
    print("Done.")

if __name__ == "__main__":
    main()
