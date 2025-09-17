#!/usr/bin/env python3
"""
Sequential PDF Processor for input1.pdf to input7.pdf
Processes each PDF individually and combines all results
"""

import os
import shutil
import pandas as pd
from datetime import datetime
import subprocess
import glob

def process_sequential_pdfs():
    """Process input1.pdf through input7.pdf sequentially"""
    print("🚀 SEQUENTIAL PDF PROCESSOR (input1 - input7)")
    print("=" * 60)
    
    # Check for all required PDFs
    required_pdfs = [f"input{i}.pdf" for i in range(1, 8)]
    missing_pdfs = []
    
    for pdf in required_pdfs:
        if not os.path.exists(pdf):
            missing_pdfs.append(pdf)
    
    if missing_pdfs:
        print(f"❌ Missing PDFs: {', '.join(missing_pdfs)}")
        print("Please ensure all PDFs are named input1.pdf through input7.pdf")
        return
    
    print("✅ All 7 PDFs found:")
    for i, pdf in enumerate(required_pdfs, 1):
        size_mb = os.path.getsize(pdf) / (1024 * 1024)
        print(f"  {i}. {pdf} ({size_mb:.1f} MB)")
    
    # Create backup of current input.pdf if it exists
    if os.path.exists("input.pdf"):
        backup_name = f"input_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        shutil.copy2("input.pdf", backup_name)
        print(f"\n💾 Backed up existing input.pdf as {backup_name}")
    
    # Process each PDF
    all_results = []
    processing_log = []
    
    print(f"\n🔄 PROCESSING SEQUENCE:")
    print("=" * 60)
    
    for i in range(1, 8):
        current_pdf = f"input{i}.pdf"
        print(f"\n📄 PROCESSING {current_pdf} ({i}/7)")
        print("-" * 40)
        
        try:
            # Copy current PDF to input.pdf
            shutil.copy2(current_pdf, "input.pdf")
            print(f"  ✅ Copied {current_pdf} to input.pdf")
            
            # Run the improved parser
            print(f"  🔄 Running KRA parser...")
            result = subprocess.run([
                "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
                "improved_kra_parser_clean.py"
            ], capture_output=True, text=True, cwd="C:/Users/wisem/OneDrive/Desktop/Data Extraction")
            
            if result.returncode == 0:
                print(f"  ✅ Parser completed successfully")
                
                # Find the latest output file
                output_files = glob.glob("final_kra_tax_notices_*.xlsx")
                if output_files:
                    latest_file = max(output_files, key=os.path.getctime)
                    
                    # Read the results
                    df = pd.read_excel(latest_file)
                    
                    # Add source PDF information
                    df['Source PDF'] = current_pdf
                    df['Processing Order'] = i
                    
                    all_results.append(df)
                    
                    # Rename the output file
                    new_name = f"results_{current_pdf.replace('.pdf', '')}.xlsx"
                    shutil.move(latest_file, new_name)
                    
                    print(f"  📊 Extracted {len(df)} records")
                    print(f"  💾 Saved as {new_name}")
                    
                    # Log processing info
                    processing_log.append({
                        'PDF': current_pdf,
                        'Records': len(df),
                        'Status': 'Success',
                        'Output File': new_name
                    })
                    
                else:
                    print(f"  ❌ No output file generated")
                    processing_log.append({
                        'PDF': current_pdf,
                        'Records': 0,
                        'Status': 'No output file',
                        'Output File': 'None'
                    })
            else:
                print(f"  ❌ Parser failed with error:")
                print(f"  {result.stderr}")
                processing_log.append({
                    'PDF': current_pdf,
                    'Records': 0,
                    'Status': f'Parser error: {result.stderr[:50]}...',
                    'Output File': 'None'
                })
                
        except Exception as e:
            print(f"  ❌ Error processing {current_pdf}: {str(e)}")
            processing_log.append({
                'PDF': current_pdf,
                'Records': 0,
                'Status': f'Exception: {str(e)[:50]}...',
                'Output File': 'None'
            })
    
    # Clean up - remove temporary input.pdf
    if os.path.exists("input.pdf"):
        os.remove("input.pdf")
        print(f"\n🧹 Cleaned up temporary input.pdf")
    
    # Combine all results
    if all_results:
        print(f"\n📊 COMBINING RESULTS FROM ALL PDFS")
        print("=" * 60)
        
        combined_df = pd.concat(all_results, ignore_index=True)
        
        # Create final output file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_output = f"FINAL_ALL_7_PDFS_COMBINED_{timestamp}.xlsx"
        
        combined_df.to_excel(final_output, index=False, engine='openpyxl')
        
        # Display final summary
        print(f"🎉 PROCESSING COMPLETE!")
        print("=" * 60)
        print(f"📊 Total Records: {len(combined_df)}")
        print(f"📁 PDFs Processed: {len(all_results)}")
        print(f"💾 Final Output: {final_output}")
        
        # Summary by PDF
        print(f"\n📋 RECORDS BY PDF:")
        pdf_summary = combined_df['Source PDF'].value_counts().sort_index()
        for pdf, count in pdf_summary.items():
            print(f"  • {pdf}: {count} records")
        
        # Officer summary
        if 'Officer' in combined_df.columns:
            officer_summary = combined_df['Officer'].value_counts()
            print(f"\n👥 OFFICERS FOUND:")
            for officer, count in officer_summary.items():
                print(f"  • {officer}: {count} records")
        
        # Amount summary
        if 'Pre Amount' in combined_df.columns:
            records_with_amounts = combined_df['Pre Amount'].notna().sum()
            multi_year_records = combined_df['Pre Amount'].astype(str).str.contains('|', na=False).sum()
            print(f"\n💰 TAX AMOUNTS:")
            print(f"  • Records with amounts: {records_with_amounts}/{len(combined_df)}")
            print(f"  • Records with multiple years: {multi_year_records}")
        
        # Show sample records
        print(f"\n📋 SAMPLE RECORDS:")
        for i, row in combined_df.head(5).iterrows():
            pdf_source = row.get('Source PDF', 'Unknown')
            taxpayer = str(row.get('Taxpayer Name', 'Unknown'))[:30]
            amount = str(row.get('Pre Amount', 'No amount'))[:25] if pd.notna(row.get('Pre Amount')) else 'No amount'
            print(f"  {i+1}. [{pdf_source}] {taxpayer} - {amount}")
        
        if len(combined_df) > 5:
            print(f"  ... and {len(combined_df) - 5} more records")
        
        print(f"\n✅ SUCCESS: All 7 PDFs processed and combined!")
        print(f"📄 Master file: {final_output}")
        
        # Create processing log
        log_df = pd.DataFrame(processing_log)
        log_file = f"processing_log_{timestamp}.xlsx"
        log_df.to_excel(log_file, index=False)
        print(f"📝 Processing log: {log_file}")
        
    else:
        print(f"\n❌ No data extracted from any PDF!")
        print("Please check the individual PDF files and try again.")
    
    # Display processing log
    print(f"\n📝 PROCESSING LOG:")
    print("=" * 60)
    for log_entry in processing_log:
        status_icon = "✅" if log_entry['Status'] == 'Success' else "❌"
        print(f"{status_icon} {log_entry['PDF']}: {log_entry['Records']} records - {log_entry['Status']}")

if __name__ == "__main__":
    process_sequential_pdfs()
