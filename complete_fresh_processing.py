import os
import shutil
import subprocess
import pandas as pd
from datetime import datetime
import sys

def delete_ocr_cache():
    """Delete the all_extracted_text directory to force fresh extraction"""
    ocr_dir = "all_extracted_text"
    if os.path.exists(ocr_dir):
        print(f"  🗑️ Deleting old OCR cache...")
        shutil.rmtree(ocr_dir)
        print(f"  ✅ OCR cache cleared")
    else:
        print(f"  ℹ️ No OCR cache to clear")

def run_ocr_extraction(pdf_path):
    """Run OCR extraction for a specific PDF"""
    print(f"  🔍 Running OCR extraction for {pdf_path}...")
    
    # Copy PDF to input.pdf (required by OCR script)
    if os.path.exists("input.pdf"):
        os.remove("input.pdf")
    shutil.copy2(pdf_path, "input.pdf")
    
    # Run OCR extraction script
    try:
        result = subprocess.run([
            "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
            "pdf_to_text_ocr.py"
        ], capture_output=True, text=True, timeout=300)  # 5 minute timeout per PDF
        
        if result.returncode == 0:
            print(f"  ✅ OCR extraction completed")
            return True
        else:
            print(f"  ❌ OCR extraction failed: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        print(f"  ⏰ OCR extraction timed out")
        return False
    except Exception as e:
        print(f"  ❌ OCR extraction error: {e}")
        return False

def run_data_parser():
    """Run the data parser on the extracted text"""
    print(f"  🎯 Running data parser...")
    
    try:
        result = subprocess.run([
            "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
            "accurate_kra_parser.py"
        ], capture_output=True, text=True, timeout=60)  # 1 minute timeout for parsing
        
        if result.returncode == 0:
            print(f"  ✅ Data parsing completed")
            return True
        else:
            print(f"  ❌ Data parsing failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"  ❌ Data parsing error: {e}")
        return False

def process_single_pdf_complete(pdf_path):
    """Complete processing of a single PDF with fresh OCR and parsing"""
    print(f"\\n📄 PROCESSING {pdf_path}")
    print("=" * 50)
    
    # Step 1: Clear old OCR cache
    delete_ocr_cache()
    
    # Step 2: Run fresh OCR extraction
    if not run_ocr_extraction(pdf_path):
        return None
    
    # Step 3: Run data parser
    if not run_data_parser():
        return None
    
    # Step 4: Check for result files
    result_files = [f for f in os.listdir('.') if f.startswith('ACCURATE_KRA_extraction_') and f.endswith('.xlsx')]
    if result_files:
        # Get the most recent file
        latest_file = max(result_files, key=os.path.getmtime)
        print(f"  📊 Found result file: {latest_file}")
        
        # Read and process the data
        df = pd.read_excel(latest_file)
        df['Source PDF'] = os.path.basename(pdf_path)
        
        # Save with unique name
        base_name = os.path.splitext(os.path.basename(pdf_path))[0]
        output_file = f"COMPLETE_results_{base_name}.xlsx"
        df.to_excel(output_file, index=False)
        
        print(f"  💾 Saved as {output_file}")
        print(f"  📈 Records: {len(df)}")
        
        # Show sample data to verify uniqueness
        if len(df) > 0:
            sample = df.iloc[0]
            print(f"  🎯 Sample: {sample['Taxpayer Name']} (PIN: {sample['PIN']})")
        
        return df
    else:
        print(f"  ❌ No result file found")
        return None

def main():
    """Process all 7 PDFs with complete fresh extraction"""
    print("🎯 COMPLETE FRESH PROCESSING FOR ALL 7 PDFS")
    print("=" * 60)
    
    # Check for required files
    pdf_files = [f"input{i}.pdf" for i in range(1, 8)]
    existing_pdfs = [pdf for pdf in pdf_files if os.path.exists(pdf)]
    
    if len(existing_pdfs) != 7:
        print(f"❌ Expected 7 PDFs, found {len(existing_pdfs)}")
        return
    
    required_scripts = ["pdf_to_text_ocr.py", "accurate_kra_parser.py"]
    missing_scripts = [script for script in required_scripts if not os.path.exists(script)]
    if missing_scripts:
        print(f"❌ Missing required scripts: {missing_scripts}")
        return
    
    print(f"✅ All 7 PDFs found")
    print(f"✅ Required scripts found")
    
    all_dataframes = []
    processing_log = []
    
    # Process each PDF completely
    for i, pdf_file in enumerate(existing_pdfs, 1):
        try:
            print(f"\\n🔄 PROCESSING {pdf_file} ({i}/7)")
            print("=" * 50)
            
            df = process_single_pdf_complete(pdf_file)
            
            if df is not None:
                all_dataframes.append(df)
                processing_log.append({
                    'PDF': pdf_file,
                    'Records': len(df),
                    'Status': 'Success',
                    'Sample Name': df.iloc[0]['Taxpayer Name'] if len(df) > 0 else 'N/A',
                    'Sample PIN': df.iloc[0]['PIN'] if len(df) > 0 else 'N/A'
                })
                print(f"✅ SUCCESS: {pdf_file}")
            else:
                processing_log.append({
                    'PDF': pdf_file,
                    'Records': 0,
                    'Status': 'Failed',
                    'Sample Name': 'N/A',
                    'Sample PIN': 'N/A'
                })
                print(f"❌ FAILED: {pdf_file}")
        
        except KeyboardInterrupt:
            print(f"\\n⚠️ Process interrupted by user")
            break
        except Exception as e:
            print(f"❌ ERROR: {pdf_file} - {str(e)}")
            processing_log.append({
                'PDF': pdf_file,
                'Records': 0,
                'Status': f'Error: {str(e)}',
                'Sample Name': 'N/A',
                'Sample PIN': 'N/A'
            })
    
    # Clean up
    if os.path.exists("input.pdf"):
        os.remove("input.pdf")
    
    # Combine results
    if all_dataframes:
        print(f"\\n📊 COMBINING RESULTS FROM {len(all_dataframes)} PDFS")
        print("=" * 60)
        
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        combined_df['Processing Order'] = range(1, len(combined_df) + 1)
        
        # Final output
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_output = f"FINAL_COMPLETE_ALL_7_PDFS_{timestamp}.xlsx"
        combined_df.to_excel(final_output, index=False)
        
        # Processing log
        log_df = pd.DataFrame(processing_log)
        log_output = f"COMPLETE_processing_log_{timestamp}.xlsx"
        log_df.to_excel(log_output, index=False)
        
        print(f"🎉 PROCESSING COMPLETE!")
        print(f"📄 Final File: {final_output}")
        print(f"📊 Total Records: {len(combined_df)}")
        print(f"📁 PDFs Processed: {len(all_dataframes)}")
        print(f"📝 Log File: {log_output}")
        
        # Verification - show first record from each PDF
        print(f"\\n🔍 VERIFICATION - FIRST RECORD FROM EACH PDF:")
        print("=" * 60)
        for pdf in sorted(combined_df['Source PDF'].unique()):
            pdf_data = combined_df[combined_df['Source PDF'] == pdf]
            if len(pdf_data) > 0:
                first_record = pdf_data.iloc[0]
                print(f"  {pdf}: {first_record['Taxpayer Name']} (PIN: {first_record['PIN']})")
        
        # Check for uniqueness
        unique_first_names = combined_df.groupby('Source PDF')['Taxpayer Name'].first().nunique()
        print(f"\\n📈 UNIQUENESS CHECK:")
        print(f"  • Different first taxpayer names across PDFs: {unique_first_names}/7")
        if unique_first_names == 7:
            print("  ✅ All PDFs have different data - SUCCESS!")
        elif unique_first_names == 1:
            print("  ❌ All PDFs have same data - ISSUE PERSISTS")
        else:
            print(f"  ⚠️ Some PDFs have different data - PARTIAL SUCCESS")
        
        print(f"\\n📋 PROCESSING SUMMARY:")
        for log in processing_log:
            status_icon = "✅" if log['Status'] == 'Success' else "❌"
            print(f"  {status_icon} {log['PDF']}: {log['Records']} records - {log['Sample Name'][:30]}")
    
    else:
        print("❌ No data extracted from any PDF!")

if __name__ == "__main__":
    main()
