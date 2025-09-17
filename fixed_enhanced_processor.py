import os
import shutil
import subprocess
import pandas as pd
from datetime import datetime
import time
import re

def clear_cache():
    """Clear OCR cache for fresh extraction"""
    print("Clearing OCR cache...")
    for cache_dir in ["all_extracted_text", "extracted_text"]:
        if os.path.exists(cache_dir):
            shutil.rmtree(cache_dir)
    os.makedirs("all_extracted_text", exist_ok=True)
    print("   SUCCESS: Cache cleared")

def enhanced_ocr_all_pages(pdf_name):
    """Enhanced OCR extraction processing ALL pages"""
    print(f"Enhanced OCR extraction - ALL PAGES from {pdf_name}")
    
    # OCR command for ALL pages with enhanced settings
    ocr_command = f"""
import pdfplumber
import pytesseract
import os
from PIL import Image

# Configure Tesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\\Program Files\\Tesseract-OCR\\tesseract.exe'

print("Starting enhanced OCR extraction...")

try:
    with pdfplumber.open('input.pdf') as pdf:
        total_pages = len(pdf.pages)
        print(f"Processing ALL {{total_pages}} pages...")
        
        for page_num, page in enumerate(pdf.pages, 1):
            try:
                # Higher resolution for better OCR accuracy
                page_image = page.within_bbox((0, 0, page.width, page.height)).to_image(resolution=300)
                pil_image = page_image.original
                
                # Enhanced OCR configuration
                page_text = pytesseract.image_to_string(pil_image, 
                    config='--psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,()[]/:;-+=@#$%&*!?\\\\ \\"')
                
                # Save with UTF-8 encoding
                os.makedirs('all_extracted_text', exist_ok=True)
                with open(f'all_extracted_text/page_{{page_num:02d}}.txt', 'w', encoding='utf-8') as f:
                    f.write(page_text)
                
                if page_num % 10 == 0:
                    print(f'  Processed {{page_num}}/{{total_pages}} pages...')
                    
            except Exception as e:
                print(f'Warning: Error on page {{page_num}}: {{e}}')
                continue
        
        print(f'Enhanced OCR completed - {{total_pages}} pages processed')
        print("SUCCESS")
        
except Exception as e:
    print(f'OCR Error: {{e}}')
    print("FAILED")
"""
    
    try:
        result = subprocess.run([
            "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
            "-c", ocr_command
        ], capture_output=True, text=True, timeout=600)
        
        return "SUCCESS" in result.stdout
    except Exception as e:
        print(f"   ERROR: OCR Error: {e}")
        return False

def run_enhanced_parser():
    """Run the enhanced parser"""
    print("Running enhanced parser...")
    
    try:
        result = subprocess.run([
            "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
            "enhanced_kra_parser.py"
        ], capture_output=True, text=True, timeout=120)
        
        if result.returncode == 0:
            print("   SUCCESS: Parser completed successfully")
            return True
        else:
            print(f"   ERROR: Parser failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"   ERROR: Parser error: {e}")
        return False

def process_single_pdf_fixed(pdf_name):
    """Fixed processing with working components"""
    print(f"\nFIXED ENHANCED PROCESSING {pdf_name}")
    print("=" * 60)
    
    try:
        # Step 1: Clear cache
        clear_cache()
        
        # Step 2: Setup PDF
        print(f"Setting up {pdf_name}...")
        if os.path.exists("input.pdf"):
            os.remove("input.pdf")
        shutil.copy2(pdf_name, "input.pdf")
        print("   SUCCESS: PDF ready")
        
        # Step 3: Enhanced OCR (ALL pages)
        print("Running enhanced OCR (ALL PAGES)...")
        if not enhanced_ocr_all_pages(pdf_name):
            print("   ERROR: Enhanced OCR failed")
            return None
        print("   SUCCESS: Enhanced OCR completed")
        
        # Step 4: Run enhanced parser
        if not run_enhanced_parser():
            print("   ERROR: Enhanced parser failed")
            return None
        
        # Step 5: Find result file
        enhanced_files = [f for f in os.listdir('.') if f.startswith('ENHANCED_KRA_extraction_') and f.endswith('.xlsx')]
        if enhanced_files:
            latest_file = max(enhanced_files, key=os.path.getmtime)
            df = pd.read_excel(latest_file)
            
            print(f"   SUCCESS: Extracted {len(df)} enhanced records")
            
            if len(df) > 0:
                # Show sample
                first = df.iloc[0]
                print(f"   Sample: {first['Taxpayer Name']} (PIN: {first['PIN']})")
                if pd.notna(first['Date']):
                    print(f"   Date: {first['Date']}")
                if pd.notna(first['Officer']):
                    print(f"   Officer: {first['Officer']}")
                
                # Save with PDF name
                base_name = os.path.splitext(pdf_name)[0]
                output_name = f"FIXED_{base_name}_enhanced.xlsx"
                df.to_excel(output_name, index=False)
                print(f"   SAVED: {output_name}")
                
                return {
                    'pdf': pdf_name,
                    'records': len(df),
                    'file': output_name,
                    'dataframe': df
                }
            else:
                print("   ERROR: No records found")
                return None
        else:
            print("   ERROR: No enhanced result file found")
            return None
            
    except Exception as e:
        print(f"   ERROR: {e}")
        return None

def main():
    """Fixed enhanced processing of all 7 PDFs"""
    print("FIXED ENHANCED PROCESSING - COMPLETE & ACCURATE")
    print("=" * 70)
    
    pdf_files = [f"input{i}.pdf" for i in range(1, 8)]
    results = []
    
    for i, pdf_file in enumerate(pdf_files, 1):
        if os.path.exists(pdf_file):
            print(f"\nPROCESSING {pdf_file} ({i}/7)")
            
            result = process_single_pdf_fixed(pdf_file)
            
            if result:
                results.append(result)
                print(f"SUCCESS: {pdf_file} - {result['records']} enhanced records")
            else:
                print(f"FAILED: {pdf_file}")
            
            time.sleep(2)  # Brief pause
        else:
            print(f"ERROR: {pdf_file} not found")
    
    # Cleanup
    if os.path.exists("input.pdf"):
        os.remove("input.pdf")
    
    # Combine results
    if results:
        print(f"\nCOMBINING {len(results)} ENHANCED EXTRACTIONS")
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
        final_file = f"FINAL_FIXED_ENHANCED_ALL_7_PDFS_{timestamp}.xlsx"
        combined_df.to_excel(final_file, index=False)
        
        print(f"FIXED ENHANCED PROCESSING COMPLETE!")
        print(f"Final Enhanced File: {final_file}")
        print(f"Total Enhanced Records: {len(combined_df)}")
        print(f"PDFs Processed: {len(results)}")
        
        # Enhanced quality metrics
        dates_filled = combined_df['Date'].notna().sum()
        officers_filled = combined_df['Officer'].notna().sum()
        amounts_filled = combined_df['Pre Amount'].notna().sum()
        notices_filled = combined_df['Notice'].notna().sum()
        names_filled = combined_df['Taxpayer Name'].notna().sum()
        
        print(f"\nENHANCED DATA QUALITY:")
        print(f"  Names filled: {names_filled}/{len(combined_df)} ({names_filled/len(combined_df)*100:.1f}%)")
        print(f"  Dates filled: {dates_filled}/{len(combined_df)} ({dates_filled/len(combined_df)*100:.1f}%)")
        print(f"  Notices filled: {notices_filled}/{len(combined_df)} ({notices_filled/len(combined_df)*100:.1f}%)")
        print(f"  Officers filled: {officers_filled}/{len(combined_df)} ({officers_filled/len(combined_df)*100:.1f}%)")
        print(f"  Amounts filled: {amounts_filled}/{len(combined_df)} ({amounts_filled/len(combined_df)*100:.1f}%)")
        
        print(f"\nENHANCED PROCESSING SUMMARY:")
        for result in results:
            print(f"  SUCCESS: {result['pdf']}: {result['records']} enhanced records -> {result['file']}")
        
        # Show sample of final data
        if len(combined_df) > 0:
            print(f"\nSAMPLE ENHANCED DATA:")
            sample = combined_df.iloc[0]
            print(f"  Date: {sample['Date']}")
            print(f"  Notice: {sample['Notice']}")
            print(f"  Name: {sample['Taxpayer Name']}")
            print(f"  PIN: {sample['PIN']}")
            print(f"  Amount: {sample['Pre Amount']}")
            print(f"  Officer: {sample['Officer']}")
    
    else:
        print("ERROR: No PDFs processed successfully")

if __name__ == "__main__":
    main()
