import pdfplumber
import pandas as pd
from PIL import Image
import pytesseract
import os
import shutil
from datetime import datetime
import re

# Configure Tesseract path
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_and_process_single_pdf(pdf_path):
    """Extract OCR text and process a single PDF completely"""
    print(f"\n📄 PROCESSING {pdf_path}")
    print("=" * 50)
    
    # Step 1: Fresh OCR extraction
    print("  🔍 Performing fresh OCR extraction...")
    
    # Create/clear the all_extracted_text directory
    ocr_dir = "all_extracted_text"
    if os.path.exists(ocr_dir):
        shutil.rmtree(ocr_dir)
    os.makedirs(ocr_dir)
    
    # Extract text from PDF
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        print(f"  📑 Processing {total_pages} pages...")
        
        for page_num, page in enumerate(pdf.pages, 1):
            print(f"    Page {page_num}/{total_pages}...", end=" ")
            
            try:
                # Convert page to image
                page_image = page.within_bbox((0, 0, page.width, page.height)).to_image(resolution=300)
                pil_image = page_image.original
                
                # Use OCR to extract text
                page_text = pytesseract.image_to_string(pil_image, config='--psm 6')
                
                # Save page text to file
                with open(f"{ocr_dir}/page_{page_num:02d}.txt", "w", encoding="utf-8") as f:
                    f.write(page_text)
                
                print("✅")
            except Exception as e:
                print(f"❌ Error: {e}")
    
    print("  ✅ OCR extraction completed")
    
    # Step 2: Parse the extracted text using our proven logic
    print("  🎯 Parsing extracted data...")
    
    records = []
    
    # Read all text files and process
    for page_num in range(1, total_pages + 1):
        page_file = f"{ocr_dir}/page_{page_num:02d}.txt"
        if os.path.exists(page_file):
            with open(page_file, 'r', encoding='utf-8') as f:
                page_text = f.read()
            
            # Extract data from this page
            page_records = extract_kra_data_from_page(page_text, page_num)
            records.extend(page_records)
    
    # Remove duplicates based on PIN
    unique_records = []
    seen_pins = set()
    for record in records:
        if record['PIN'] and record['PIN'] not in seen_pins:
            unique_records.append(record)
            seen_pins.add(record['PIN'])
    
    print(f"  📊 Found {len(unique_records)} unique records")
    
    if unique_records:
        # Create DataFrame
        df = pd.DataFrame(unique_records)
        df['Source PDF'] = os.path.basename(pdf_path)
        df['Processing Order'] = range(1, len(df) + 1)
        
        # Save individual file
        base_name = os.path.splitext(os.path.basename(pdf_path))[0]
        output_file = f"FRESH_results_{base_name}.xlsx"
        df.to_excel(output_file, index=False)
        
        print(f"  💾 Saved as {output_file}")
        
        # Quality summary
        dates = df['Date'].notna().sum()
        amounts = df['Pre Amount'].notna().sum()
        officers = df['Officer'].notna().sum()
        pins = df['PIN'].notna().sum()
        
        print(f"  📈 Quality: {pins} PINs, {dates} dates, {amounts} amounts, {officers} officers")
        
        return df
    else:
        print("  ❌ No records found")
        return None

def extract_kra_data_from_page(page_text, page_num):
    """Extract KRA data from a single page of text"""
    records = []
    lines = page_text.split('\\n')
    
    current_record = {
        'Date': None,
        'Notice': None,
        'Taxpayer Name': None,
        'PIN': None,
        'Pre Amount': None,
        'Final Amount': 'BLANK',
        'Officer': None
    }
    
    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue
        
        # PIN extraction (strongest identifier)
        pin_match = re.search(r'\\b([A-Z]\\w{9}[A-Z])\\b', line)
        if pin_match:
            pin = pin_match.group(1)
            
            # If we already have a record in progress, save it first
            if current_record['PIN']:
                records.append(current_record.copy())
            
            # Start new record
            current_record = {
                'Date': None,
                'Notice': None,
                'Taxpayer Name': None,
                'PIN': pin,
                'Pre Amount': None,
                'Final Amount': 'BLANK',
                'Officer': None
            }
            
            # Extract taxpayer name (before PIN in same line)
            name_part = line.split(pin)[0].strip()
            if len(name_part) > 5:  # Reasonable name length
                current_record['Taxpayer Name'] = name_part
            
        # Date extraction
        if not current_record['Date']:
            date_patterns = [
                r'(\\d{1,2}(?:st|nd|rd|th)?\\s+\\w+,?\\s+\\d{4})',
                r'(\\d{1,2}\\s+\\w+\\s+\\d{4})',
                r'(\\w+\\s+\\d{1,2},?\\s+\\d{4})'
            ]
            for pattern in date_patterns:
                date_match = re.search(pattern, line, re.IGNORECASE)
                if date_match:
                    current_record['Date'] = date_match.group(1).strip()
                    break
        
        # Officer extraction
        if 'do not hesitate to contact' in line.lower():
            # Look for officer name after this phrase
            officer_text = line.lower().split('do not hesitate to contact')[1]
            officer_match = re.search(r'([A-Z][a-z]+\\s+[A-Z][a-z]+)', officer_text)
            if officer_match:
                current_record['Officer'] = officer_match.group(1)
            else:
                # Check next few lines
                for j in range(i+1, min(i+4, len(lines))):
                    next_line = lines[j].strip()
                    officer_match = re.search(r'([A-Z][a-z]+\\s+[A-Z][a-z]+)', next_line)
                    if officer_match:
                        current_record['Officer'] = officer_match.group(1)
                        break
        
        # Amount extraction
        if any(keyword in line.lower() for keyword in ['total tax', 'total amount']):
            amounts = re.findall(r'([\\d,]+\\.\\d{2})', line)
            if amounts:
                current_record['Pre Amount'] = ' | '.join(amounts)
    
    # Add the last record if it has a PIN
    if current_record['PIN']:
        records.append(current_record)
    
    return records

def main():
    """Process all 7 PDFs with fresh OCR extraction each time"""
    print("🎯 FRESH OCR EXTRACTION FOR ALL 7 PDFS")
    print("=" * 60)
    
    # Check for PDFs
    pdf_files = [f"input{i}.pdf" for i in range(1, 8)]
    existing_pdfs = [pdf for pdf in pdf_files if os.path.exists(pdf)]
    
    if len(existing_pdfs) != 7:
        print(f"❌ Expected 7 PDFs, found {len(existing_pdfs)}")
        return
    
    print(f"✅ All 7 PDFs found")
    
    all_dataframes = []
    processing_log = []
    
    # Process each PDF with fresh OCR
    for i, pdf_file in enumerate(existing_pdfs, 1):
        try:
            print(f"\\n🔄 PROCESSING {pdf_file} ({i}/7)")
            print("=" * 50)
            
            df = extract_and_process_single_pdf(pdf_file)
            
            if df is not None:
                all_dataframes.append(df)
                processing_log.append({
                    'PDF': pdf_file,
                    'Records': len(df),
                    'Status': 'Success'
                })
                print(f"✅ SUCCESS: {pdf_file}")
            else:
                processing_log.append({
                    'PDF': pdf_file,
                    'Records': 0,
                    'Status': 'Failed'
                })
                print(f"❌ FAILED: {pdf_file}")
                
        except Exception as e:
            print(f"❌ ERROR: {pdf_file} - {str(e)}")
            processing_log.append({
                'PDF': pdf_file,
                'Records': 0,
                'Status': f'Error: {str(e)}'
            })
    
    # Combine results
    if all_dataframes:
        print(f"\\n📊 COMBINING RESULTS")
        print("=" * 50)
        
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        
        # Final output
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_output = f"FINAL_FRESH_OCR_ALL_7_PDFS_{timestamp}.xlsx"
        combined_df.to_excel(final_output, index=False)
        
        print(f"🎉 SUCCESS!")
        print(f"📄 File: {final_output}")
        print(f"📊 Total Records: {len(combined_df)}")
        print(f"📁 PDFs: {combined_df['Source PDF'].nunique()}")
        
        # Show unique data from each PDF
        print(f"\\n📋 VERIFICATION - FIRST RECORD FROM EACH PDF:")
        for pdf in sorted(combined_df['Source PDF'].unique()):
            pdf_data = combined_df[combined_df['Source PDF'] == pdf]
            if len(pdf_data) > 0:
                first_record = pdf_data.iloc[0]
                print(f"  {pdf}: {first_record['Taxpayer Name']} (PIN: {first_record['PIN']})")
        
        print(f"\\n📈 PROCESSING SUMMARY:")
        for log in processing_log:
            status_icon = "✅" if log['Status'] == 'Success' else "❌"
            print(f"  {status_icon} {log['PDF']}: {log['Records']} records")
    
    else:
        print("❌ No data extracted!")

if __name__ == "__main__":
    main()
