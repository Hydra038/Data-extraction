import os
import shutil
import subprocess
import pandas as pd
from datetime import datetime
import time
import re

def enhanced_ocr_extraction(pdf_name):
    """Enhanced OCR extraction processing ALL pages"""
    print(f"🔍 ENHANCED OCR EXTRACTION - ALL PAGES")
    
    # Enhanced OCR script that processes ALL pages
    ocr_script = f"""
import pdfplumber
import pytesseract
import os
from PIL import Image

# Configure Tesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\\Program Files\\Tesseract-OCR\\tesseract.exe'

print("Starting enhanced OCR extraction...")

# Process ALL pages from input.pdf
with pdfplumber.open('input.pdf') as pdf:
    total_pages = len(pdf.pages)
    print(f"Processing ALL {{total_pages}} pages...")
    
    for page_num, page in enumerate(pdf.pages, 1):
        try:
            # Higher resolution for better OCR accuracy
            page_image = page.within_bbox((0, 0, page.width, page.height)).to_image(resolution=300)
            pil_image = page_image.original
            
            # Enhanced OCR configuration for better text extraction
            page_text = pytesseract.image_to_string(pil_image, config='--psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,()[]/:;-+=@#$%&*!?\\' \\"')
            
            # Save with proper encoding
            with open(f'all_extracted_text/page_{{page_num:02d}}.txt', 'w', encoding='utf-8') as f:
                f.write(page_text)
            
            if page_num % 5 == 0:
                print(f'  Processed {{page_num}}/{{total_pages}} pages...')
                
        except Exception as e:
            print(f'Warning: Error on page {{page_num}}: {{e}}')
            # Continue processing other pages even if one fails
            continue

print(f'Enhanced OCR completed - {{total_pages}} pages processed')
"""
    
    result = subprocess.run([
        "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
        "-c", ocr_script
    ], capture_output=True, text=True, timeout=600)  # 10 minute timeout
    
    return result.returncode == 0

def enhanced_data_extraction():
    """Enhanced data extraction with complete field filling"""
    print("🎯 ENHANCED DATA EXTRACTION - COMPLETE FIELDS")
    
    extraction_script = """
import os
import re
import pandas as pd
from datetime import datetime

def extract_complete_kra_data():
    records = []
    all_text_files = [f for f in os.listdir('all_extracted_text') if f.endswith('.txt')]
    
    print(f"Processing {len(all_text_files)} text files for complete extraction...")
    
    # Read all text content
    all_content = ""
    page_contents = {}
    
    for txt_file in sorted(all_text_files):
        with open(f'all_extracted_text/{txt_file}', 'r', encoding='utf-8') as f:
            content = f.read()
            page_num = int(txt_file.replace('page_', '').replace('.txt', ''))
            page_contents[page_num] = content
            all_content += f"\\n\\n=== PAGE {page_num} ===\\n\\n" + content
    
    # Enhanced patterns for complete extraction
    
    # Find all PINs first (strongest identifier)
    pin_pattern = r'\\b([A-Z]\\w{9}[A-Z])\\b'
    pins_found = re.findall(pin_pattern, all_content)
    unique_pins = list(set(pins_found))
    
    print(f"Found {len(unique_pins)} unique PINs")
    
    for pin in unique_pins:
        record = {
            'Date': None,
            'Notice': None,
            'Taxpayer Name': None,
            'PIN': pin,
            'Pre Amount': None,
            'Final Amount': 'BLANK',
            'Officer': None
        }
        
        # Find text context around this PIN
        pin_contexts = []
        for page_num, content in page_contents.items():
            if pin in content:
                lines = content.split('\\n')
                for i, line in enumerate(lines):
                    if pin in line:
                        # Get context: 10 lines before and after
                        start = max(0, i-10)
                        end = min(len(lines), i+11)
                        context = '\\n'.join(lines[start:end])
                        pin_contexts.append((page_num, context, i))
        
        # Extract data from the richest context
        best_context = ""
        for page_num, context, line_num in pin_contexts:
            if len(context) > len(best_context):
                best_context = context
        
        if best_context:
            # Enhanced date extraction - multiple patterns and formats
            date_patterns = [
                r'(\\d{1,2}(?:st|nd|rd|th)?\\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\\s*,?\\s*\\d{4})',
                r'(\\d{1,2}\\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\\s+\\d{4})',
                r'((?:January|February|March|April|May|June|July|August|September|October|November|December)\\s+\\d{1,2}\\s*,?\\s*\\d{4})',
                r'(\\d{1,2}(?:st|nd|rd|th)?\\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\\w*\\s*,?\\s*\\d{4})',
                r'(\\d{1,2}\\s+(?:JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER)\\s*,?\\s*\\d{4})',
                r'(\\d{1,2}\\s*[/-]\\s*\\d{1,2}\\s*[/-]\\s*\\d{2,4})',
                r'(\\d{1,2}(?:TH|ST|ND|RD)?\\s*(?:AUGUST|SEPTEMBER)\\s*,?\\s*\\d{4})'
            ]
            
            for pattern in date_patterns:
                dates = re.findall(pattern, best_context, re.IGNORECASE)
                if dates and not record['Date']:
                    # Clean and format the date
                    date_str = dates[0].strip()
                    date_str = re.sub(r'\\s+', ' ', date_str)  # Normalize spaces
                    record['Date'] = date_str
                    break
            
            # Enhanced taxpayer name extraction
            pin_line_match = re.search(f'(.+?)\\s*{re.escape(pin)}', best_context)
            if pin_line_match:
                name_candidate = pin_line_match.group(1).strip()
                # Clean up the name
                name_candidate = re.sub(r'^.*?(?:PIN:|TAXPAYER:|NAME:)', '', name_candidate, flags=re.IGNORECASE).strip()
                name_candidate = re.sub(r'[^A-Za-z0-9\\s&\\-\\.(),]', '', name_candidate).strip()
                if len(name_candidate) > 3 and not re.match(r'^\\d+$', name_candidate):
                    record['Taxpayer Name'] = name_candidate.upper()
            
            # Enhanced notice extraction
            notice_patterns = [
                r'(?:NOTICE|Notice)\\s+(?:NO\\.?|NUMBER|#)?\\s*([A-Z0-9\\-/]+)',
                r'(?:RE:|Subject:)\\s*(.+?)(?:under|dated|\\n)',
                r'(NOTICE\\s+UNDER\\s+SECTION\\s+\\d+)',
                r'(TAX\\s+COMPLIANCE\\s+NOTICE)',
                r'(DEMAND\\s+NOTICE)',
                r'(ASSESSMENT\\s+NOTICE)'
            ]
            
            for pattern in notice_patterns:
                notices = re.findall(pattern, best_context, re.IGNORECASE)
                if notices and not record['Notice']:
                    record['Notice'] = notices[0].strip()
                    break
            
            # Enhanced amount extraction with multiple patterns
            amount_patterns = [
                r'(?:Total\\s+Tax|Tax\\s+Due|Amount\\s+Due|Total\\s+Amount)\\s*:?\\s*(?:KSH|Ksh|KES)?\\s*([\\d,]+\\.\\d{2})',
                r'(?:KSH|Ksh|KES)\\s*([\\d,]+\\.\\d{2})',
                r'([\\d,]+\\.\\d{2})\\s*(?:as\\s+tax|total)',
                r'\\b([\\d,]+\\.\\d{2})\\b'
            ]
            
            amounts_found = []
            for pattern in amount_patterns:
                amounts = re.findall(pattern, best_context, re.IGNORECASE)
                amounts_found.extend(amounts)
            
            if amounts_found:
                # Look for year context
                years = re.findall(r'(20\\d{2})', best_context)
                if years and len(amounts_found) <= len(years):
                    # Combine amounts with years
                    amount_parts = []
                    for i, amount in enumerate(amounts_found):
                        if i < len(years):
                            amount_parts.append(f"{amount} ({years[i]})")
                        else:
                            amount_parts.append(amount)
                    record['Pre Amount'] = ' | '.join(amount_parts)
                else:
                    record['Pre Amount'] = ' | '.join(amounts_found)
            
            # Enhanced officer name extraction
            contact_patterns = [
                r'do\\s+not\\s+hesitate\\s+to\\s+contact\\s+(.+?)(?:\\n|\\.|,|$)',
                r'contact\\s+(.+?)(?:on|at|\\n|\\.|,|$)',
                r'Officer\\s*:?\\s*(.+?)(?:\\n|\\.|,|$)',
                r'(?:Yours?\\s+(?:faithfully|sincerely)\\s*,?\\s*)?([A-Z][a-z]+\\s+[A-Z][a-z]+(?:\\s+[A-Z][a-z]+)?)(?:\\s*\\n|\\s*$)',
            ]
            
            for pattern in contact_patterns:
                officers = re.findall(pattern, best_context, re.IGNORECASE | re.MULTILINE)
                if officers:
                    officer_name = officers[0].strip()
                    # Clean officer name - remove titles and clean formatting
                    officer_name = re.sub(r'^(?:Mr\\.?|Mrs?\\.?|Ms\\.?|Dr\\.?|Prof\\.?)\\s*', '', officer_name, flags=re.IGNORECASE)
                    officer_name = re.sub(r'[^A-Za-z\\s]', '', officer_name).strip()
                    officer_name = ' '.join(officer_name.split())  # Normalize spaces
                    
                    if len(officer_name) > 5 and len(officer_name.split()) >= 2:
                        record['Officer'] = officer_name.title()
                        break
        
        # Only add record if we have essential data
        if record['PIN'] and (record['Taxpayer Name'] or record['Date']):
            records.append(record)
    
    print(f"Extracted {len(records)} complete records")
    return records

# Execute the extraction
records = extract_complete_kra_data()

# Save results
if records:
    df = pd.DataFrame(records)
    
    # Create timestamped filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"ENHANCED_KRA_extraction_{timestamp}.xlsx"
    df.to_excel(output_file, index=False)
    
    print(f"Saved {len(records)} records to {output_file}")
    
    # Show sample
    if len(df) > 0:
        print(f"Sample record:")
        print(f"  Name: {df.iloc[0]['Taxpayer Name']}")
        print(f"  PIN: {df.iloc[0]['PIN']}")
        print(f"  Date: {df.iloc[0]['Date']}")
        print(f"  Officer: {df.iloc[0]['Officer']}")
else:
    print("No records extracted")
"""
    
    result = subprocess.run([
        "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
        "-c", extraction_script
    ], capture_output=True, text=True, timeout=120)
    
    return result.returncode == 0

def process_single_pdf_enhanced(pdf_name):
    """Enhanced processing with complete field extraction"""
    print(f"\n📄 ENHANCED PROCESSING {pdf_name}")
    print("=" * 50)
    
    try:
        # Step 1: Clear caches completely
        print("1. 🧹 Clearing all caches...")
        for cache_dir in ["all_extracted_text", "extracted_text"]:
            if os.path.exists(cache_dir):
                shutil.rmtree(cache_dir)
        os.makedirs("all_extracted_text", exist_ok=True)
        print("   ✅ Caches cleared")
        
        # Step 2: Setup PDF
        print(f"2. 📋 Setting up {pdf_name}...")
        if os.path.exists("input.pdf"):
            os.remove("input.pdf")
        shutil.copy2(pdf_name, "input.pdf")
        print("   ✅ PDF ready")
        
        # Step 3: Enhanced OCR extraction (ALL pages)
        print("3. 🔍 Running enhanced OCR extraction (ALL PAGES)...")
        if not enhanced_ocr_extraction(pdf_name):
            print("   ❌ Enhanced OCR failed")
            return None
        print("   ✅ Enhanced OCR completed")
        
        # Step 4: Enhanced data extraction
        print("4. 🎯 Running enhanced data extraction...")
        if not enhanced_data_extraction():
            print("   ❌ Enhanced extraction failed")
            return None
        print("   ✅ Enhanced extraction completed")
        
        # Step 5: Find and process result
        extraction_files = [f for f in os.listdir('.') if f.startswith('ENHANCED_KRA_extraction_') and f.endswith('.xlsx')]
        if extraction_files:
            latest_file = max(extraction_files, key=os.path.getmtime)
            df = pd.read_excel(latest_file)
            
            print(f"   📊 Extracted {len(df)} complete records")
            
            if len(df) > 0:
                # Show sample
                first = df.iloc[0]
                print(f"   🎯 Sample: {first['Taxpayer Name']} (PIN: {first['PIN']})")
                print(f"   📅 Date: {first['Date']}")
                print(f"   👤 Officer: {first['Officer']}")
                
                # Save with PDF name
                base_name = os.path.splitext(pdf_name)[0]
                output_name = f"ENHANCED_{base_name}_complete.xlsx"
                df.to_excel(output_name, index=False)
                print(f"   💾 Saved as {output_name}")
                
                return {
                    'pdf': pdf_name,
                    'records': len(df),
                    'file': output_name,
                    'dataframe': df
                }
            else:
                print("   ❌ No records found")
                return None
        else:
            print("   ❌ No result file found")
            return None
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None

def main():
    """Enhanced processing of all 7 PDFs with complete field extraction"""
    print("🎯 ENHANCED PROCESSING - COMPLETE & ACCURATE EXTRACTION")
    print("=" * 70)
    
    pdf_files = [f"input{i}.pdf" for i in range(1, 8)]
    results = []
    
    for i, pdf_file in enumerate(pdf_files, 1):
        if os.path.exists(pdf_file):
            print(f"\n🔄 ENHANCED PROCESSING {pdf_file} ({i}/7)")
            print("=" * 60)
            
            result = process_single_pdf_enhanced(pdf_file)
            
            if result:
                results.append(result)
                print(f"✅ SUCCESS: {pdf_file} - {result['records']} complete records")
            else:
                print(f"❌ FAILED: {pdf_file}")
            
            time.sleep(3)  # Brief pause between PDFs
        else:
            print(f"❌ {pdf_file} not found")
    
    # Cleanup
    if os.path.exists("input.pdf"):
        os.remove("input.pdf")
    
    # Combine results
    if results:
        print(f"\n📊 COMBINING {len(results)} ENHANCED EXTRACTIONS")
        print("=" * 60)
        
        all_dfs = [r['dataframe'] for r in results]
        combined_df = pd.concat(all_dfs, ignore_index=True)
        
        # Remove unwanted columns as requested
        columns_to_remove = ['Source PDF', 'Processing Order']
        for col in columns_to_remove:
            if col in combined_df.columns:
                combined_df = combined_df.drop(columns=[col])
        
        # Save final enhanced file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_file = f"FINAL_ENHANCED_COMPLETE_ALL_7_PDFS_{timestamp}.xlsx"
        combined_df.to_excel(final_file, index=False)
        
        print(f"🎉 ENHANCED PROCESSING COMPLETE!")
        print(f"📄 Final Enhanced File: {final_file}")
        print(f"📊 Total Complete Records: {len(combined_df)}")
        print(f"📁 PDFs Processed: {len(results)}")
        
        # Quality verification
        dates_filled = combined_df['Date'].notna().sum()
        officers_filled = combined_df['Officer'].notna().sum()
        amounts_filled = combined_df['Pre Amount'].notna().sum()
        
        print(f"\n📈 ENHANCED DATA QUALITY:")
        print(f"  • Dates filled: {dates_filled}/{len(combined_df)} ({dates_filled/len(combined_df)*100:.1f}%)")
        print(f"  • Officers filled: {officers_filled}/{len(combined_df)} ({officers_filled/len(combined_df)*100:.1f}%)")
        print(f"  • Amounts filled: {amounts_filled}/{len(combined_df)} ({amounts_filled/len(combined_df)*100:.1f}%)")
        
        print(f"\n📋 ENHANCED PROCESSING SUMMARY:")
        for result in results:
            print(f"  ✅ {result['pdf']}: {result['records']} complete records → {result['file']}")
    
    else:
        print("❌ No PDFs processed successfully")

if __name__ == "__main__":
    main()
