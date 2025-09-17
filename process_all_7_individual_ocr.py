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

def extract_text_from_pdf_ocr(pdf_path):
    """Extract text from PDF using OCR for each page"""
    all_text = ""
    
    # Create temporary directory for this PDF's text
    temp_dir = "temp_extracted_text"
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
    os.makedirs(temp_dir, exist_ok=True)
    
    print(f"  🔍 Extracting text from {pdf_path} using OCR...")
    
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        print(f"  📄 Processing {total_pages} pages...")
        
        for page_num, page in enumerate(pdf.pages, 1):
            print(f"    Page {page_num}/{total_pages}...", end=" ")
            
            # Convert page to image
            page_image = page.within_bbox((0, 0, page.width, page.height)).to_image(resolution=300)
            pil_image = page_image.original
            
            # Use OCR to extract text
            page_text = pytesseract.image_to_string(pil_image, config='--psm 6')
            
            # Save page text to file
            with open(f"{temp_dir}/page_{page_num:02d}.txt", "w", encoding="utf-8") as f:
                f.write(page_text)
            
            all_text += f"\\n\\n--- PAGE {page_num} ---\\n\\n" + page_text
            print("✅")
    
    return all_text, temp_dir

def extract_kra_data_from_text(text):
    """Extract KRA tax notice data from OCR text"""
    records = []
    
    # Split text into pages
    pages = text.split("--- PAGE")
    
    for page_text in pages:
        if not page_text.strip():
            continue
            
        # Look for taxpayer information patterns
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
        
        found_record = False
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Date extraction (various formats)
            date_patterns = [
                r'(\\d{1,2}(?:st|nd|rd|th)?\\s+\\w+,?\\s+\\d{4})',
                r'(\\d{1,2}\\s+\\w+\\s+\\d{4})',
                r'(\\w+\\s+\\d{1,2},?\\s+\\d{4})'
            ]
            for pattern in date_patterns:
                date_match = re.search(pattern, line, re.IGNORECASE)
                if date_match and not current_record['Date']:
                    current_record['Date'] = date_match.group(1).strip()
                    break
            
            # PIN extraction
            pin_match = re.search(r'\\b([A-Z]\\w{9}[A-Z])\\b', line)
            if pin_match and not current_record['PIN']:
                current_record['PIN'] = pin_match.group(1)
                found_record = True
            
            # Taxpayer name (usually appears before PIN)
            if pin_match and not current_record['Taxpayer Name']:
                # Look for name in previous lines or same line before PIN
                name_text = line.split(pin_match.group(1))[0].strip()
                if len(name_text) > 5:  # Ensure it's a reasonable name length
                    current_record['Taxpayer Name'] = name_text
                elif i > 0:  # Check previous line
                    prev_line = lines[i-1].strip()
                    if len(prev_line) > 5 and not re.search(r'\\d', prev_line):
                        current_record['Taxpayer Name'] = prev_line
            
            # Officer name extraction (after "do not hesitate to contact")
            if 'do not hesitate to contact' in line.lower():
                # Look for name in the same line or next few lines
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
            
            # Amount extraction (look for computation tables)
            if 'total tax' in line.lower() or 'total amount' in line.lower():
                # Extract amounts from current and surrounding lines
                amount_context = ' '.join(lines[max(0, i-2):i+3])
                amounts = re.findall(r'([\\d,]+\\.\\d{2})', amount_context)
                if amounts:
                    # Look for year context
                    years = re.findall(r'(20\\d{2})', amount_context)
                    if years:
                        # Combine amounts with years
                        amount_parts = []
                        for j, amount in enumerate(amounts):
                            if j < len(years):
                                amount_parts.append(f"{amount} ({years[j]})")
                            else:
                                amount_parts.append(amount)
                        current_record['Pre Amount'] = ' | '.join(amount_parts)
                    else:
                        current_record['Pre Amount'] = ' | '.join(amounts)
        
        # Add record if we found a PIN
        if found_record and current_record['PIN']:
            records.append(current_record.copy())
    
    return records

def process_single_pdf_accurate(pdf_path, output_prefix="ACCURATE"):
    """Process a single PDF with accurate extraction"""
    print(f"\\n📄 PROCESSING {pdf_path} - ACCURATE MODE")
    print("-" * 50)
    
    # Extract text using OCR
    extracted_text, temp_dir = extract_text_from_pdf_ocr(pdf_path)
    
    # Extract structured data
    print("  🎯 Extracting structured data...")
    records = extract_kra_data_from_text(extracted_text)
    
    # Clean up temporary directory
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
    
    if not records:
        print("  ⚠️ No records found!")
        return None
    
    # Create DataFrame
    df = pd.DataFrame(records)
    
    # Add source information
    df['Source PDF'] = os.path.basename(pdf_path)
    df['Processing Order'] = range(1, len(df) + 1)
    
    # Save to Excel
    output_file = f"{output_prefix}_results_{os.path.splitext(os.path.basename(pdf_path))[0]}.xlsx"
    df.to_excel(output_file, index=False)
    
    print(f"  ✅ Extracted {len(records)} records")
    print(f"  💾 Saved as {output_file}")
    
    # Quality summary
    dates = df['Date'].notna().sum()
    amounts = df['Pre Amount'].notna().sum()
    officers = df['Officer'].notna().sum()
    print(f"  📈 Quality: {dates} dates, {amounts} amounts, {officers} officers")
    
    return df

def main():
    """Process all 7 PDFs with accurate extraction"""
    print("🎯 ACCURATE PDF PROCESSOR WITH INDIVIDUAL OCR")
    print("=" * 60)
    
    # Check for PDFs
    pdf_files = [f"input{i}.pdf" for i in range(1, 8)]
    existing_pdfs = [pdf for pdf in pdf_files if os.path.exists(pdf)]
    
    if len(existing_pdfs) != 7:
        print(f"❌ Expected 7 PDFs, found {len(existing_pdfs)}")
        print(f"Missing: {set(pdf_files) - set(existing_pdfs)}")
        return
    
    print(f"✅ All 7 PDFs found: {existing_pdfs}")
    
    all_dataframes = []
    processing_log = []
    
    # Process each PDF individually
    for i, pdf_file in enumerate(existing_pdfs, 1):
        try:
            print(f"\\n📄 PROCESSING {pdf_file} ({i}/7)")
            print("=" * 50)
            
            df = process_single_pdf_accurate(pdf_file)
            
            if df is not None:
                all_dataframes.append(df)
                processing_log.append({
                    'PDF': pdf_file,
                    'Records': len(df),
                    'Dates': df['Date'].notna().sum(),
                    'Amounts': df['Pre Amount'].notna().sum(),
                    'Officers': df['Officer'].notna().sum(),
                    'Status': 'Success',
                    'Output File': f"ACCURATE_results_{os.path.splitext(pdf_file)[0]}.xlsx"
                })
                print(f"✅ SUCCESS: {pdf_file} processed!")
            else:
                processing_log.append({
                    'PDF': pdf_file,
                    'Records': 0,
                    'Status': 'Failed - No records found',
                    'Output File': 'None'
                })
                print(f"❌ FAILED: {pdf_file}")
                
        except Exception as e:
            print(f"❌ ERROR processing {pdf_file}: {str(e)}")
            processing_log.append({
                'PDF': pdf_file,
                'Records': 0,
                'Status': f'Error: {str(e)}',
                'Output File': 'None'
            })
    
    # Combine all results
    if all_dataframes:
        print(f"\\n📊 COMBINING RESULTS FROM {len(all_dataframes)} PDFS")
        print("=" * 60)
        
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        
        # Create final output file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_output = f"FINAL_ACCURATE_INDIVIDUAL_OCR_{timestamp}.xlsx"
        combined_df.to_excel(final_output, index=False)
        
        # Create processing log
        log_df = pd.DataFrame(processing_log)
        log_output = f"ACCURATE_processing_log_individual_{timestamp}.xlsx"
        log_df.to_excel(log_output, index=False)
        
        print(f"🎉 PROCESSING COMPLETE!")
        print(f"📊 Total Records: {len(combined_df)}")
        print(f"📁 PDFs Processed: {len(all_dataframes)}")
        print(f"💾 Final Output: {final_output}")
        print(f"📝 Processing Log: {log_output}")
        
        # Quality summary
        total_dates = combined_df['Date'].notna().sum()
        total_amounts = combined_df['Pre Amount'].notna().sum()
        total_officers = combined_df['Officer'].notna().sum()
        total_pins = combined_df['PIN'].notna().sum()
        
        print(f"\\n📈 OVERALL DATA QUALITY:")
        print(f"  • Dates: {total_dates}/{len(combined_df)} ({total_dates/len(combined_df)*100:.1f}%)")
        print(f"  • PINs: {total_pins}/{len(combined_df)} ({total_pins/len(combined_df)*100:.1f}%)")
        print(f"  • Amounts: {total_amounts}/{len(combined_df)} ({total_amounts/len(combined_df)*100:.1f}%)")
        print(f"  • Officers: {total_officers}/{len(combined_df)} ({total_officers/len(combined_df)*100:.1f}%)")
        
        print(f"\\n📋 PROCESSING LOG:")
        print("=" * 60)
        for log in processing_log:
            print(f"✅ {log['PDF']}: {log['Records']} records - {log['Status']}")
    
    else:
        print("❌ No data extracted from any PDF!")

if __name__ == "__main__":
    main()
