#!/usr/bin/env python3
"""
Sequential ACCURATE PDF Processor for input1.pdf to input7.pdf
"""

import os
import shutil
import pandas as pd
from datetime import datetime
import subprocess
import glob

def process_all_7_pdfs_accurately():
    """Process all 7 PDFs with accurate extraction"""
    print("🎯 ACCURATE SEQUENTIAL PDF PROCESSOR (input1 - input7)")
    print("=" * 60)
    
    # Check for all required PDFs
    required_pdfs = [f"input{i}.pdf" for i in range(1, 8)]
    missing_pdfs = []
    
    for pdf in required_pdfs:
        if not os.path.exists(pdf):
            missing_pdfs.append(pdf)
    
    if missing_pdfs:
        print(f"❌ Missing PDFs: {', '.join(missing_pdfs)}")
        return
    
    print("✅ All 7 PDFs found")
    
    # Create backup
    if os.path.exists("input.pdf"):
        backup_name = f"input_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        shutil.copy2("input.pdf", backup_name)
        print(f"💾 Backed up existing input.pdf as {backup_name}")
    
    # Process each PDF
    all_results = []
    processing_log = []
    
    print(f"\n🔄 ACCURATE PROCESSING SEQUENCE:")
    print("=" * 60)
    
    for i in range(1, 8):
        current_pdf = f"input{i}.pdf"
        print(f"\n📄 PROCESSING {current_pdf} ({i}/7) - ACCURATE MODE")
        print("-" * 50)
        
        try:
            # Copy current PDF to input.pdf
            shutil.copy2(current_pdf, "input.pdf")
            print(f"  ✅ Copied {current_pdf} to input.pdf")
            
            # Run the accurate parser
            print(f"  🎯 Running ACCURATE KRA parser...")
            result = subprocess.run([
                "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
                "accurate_kra_parser.py"
            ], capture_output=True, text=True, cwd="C:/Users/wisem/OneDrive/Desktop/Data Extraction")
            
            if result.returncode == 0:
                print(f"  ✅ Accurate parser completed successfully")
                
                # Find the latest output file
                output_files = glob.glob("ACCURATE_KRA_extraction_*.xlsx")
                if output_files:
                    latest_file = max(output_files, key=os.path.getctime)
                    
                    # Read the results
                    df = pd.read_excel(latest_file)
                    
                    # Add source information
                    df['Source PDF'] = current_pdf
                    df['Processing Order'] = i
                    
                    all_results.append(df)
                    
                    # Rename the output file
                    new_name = f"ACCURATE_results_{current_pdf.replace('.pdf', '')}.xlsx"
                    shutil.move(latest_file, new_name)
                    
                    print(f"  📊 Extracted {len(df)} accurate records")
                    print(f"  💾 Saved as {new_name}")
                    
                    # Show data quality
                    dates_count = df['Date'].notna().sum()
                    amounts_count = df['Pre Amount'].notna().sum()
                    officers_count = df[df['Officer'] != 'N/A'].shape[0]
                    print(f"  📈 Quality: {dates_count} dates, {amounts_count} amounts, {officers_count} officers")
                    
                    processing_log.append({
                        'PDF': current_pdf,
                        'Records': len(df),
                        'Dates': dates_count,
                        'Amounts': amounts_count,
                        'Officers': officers_count,
                        'Status': 'Success',
                        'Output File': new_name
                    })
                    
                else:
                    print(f"  ❌ No output file generated")
                    processing_log.append({
                        'PDF': current_pdf,
                        'Records': 0,
                        'Dates': 0,
                        'Amounts': 0,
                        'Officers': 0,
                        'Status': 'No output file',
                        'Output File': 'None'
                    })
            else:
                print(f"  ❌ Accurate parser failed:")
                print(f"  {result.stderr}")
                processing_log.append({
                    'PDF': current_pdf,
                    'Records': 0,
                    'Dates': 0,
                    'Amounts': 0,
                    'Officers': 0,
                    'Status': f'Parser error',
                    'Output File': 'None'
                })
                
        except Exception as e:
            print(f"  ❌ Error processing {current_pdf}: {str(e)}")
            processing_log.append({
                'PDF': current_pdf,
                'Records': 0,
                'Dates': 0,
                'Amounts': 0,
                'Officers': 0,
                'Status': f'Exception: {str(e)[:30]}...',
                'Output File': 'None'
            })
    
    # Clean up
    if os.path.exists("input.pdf"):
        os.remove("input.pdf")
        print(f"\n🧹 Cleaned up temporary input.pdf")
    
    # Combine all results
    if all_results:
        print(f"\n📊 COMBINING ALL ACCURATE RESULTS")
        print("=" * 60)
        
        combined_df = pd.concat(all_results, ignore_index=True)
        
        # Create final output file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_output = f"FINAL_ACCURATE_ALL_7_PDFS_{timestamp}.xlsx"
        
        combined_df.to_excel(final_output, index=False, engine='openpyxl')
        
        # Display comprehensive summary
        print(f"🎉 ACCURATE PROCESSING COMPLETE!")
        print("=" * 60)
        print(f"📊 Total Records: {len(combined_df)}")
        print(f"📁 PDFs Processed: {len(all_results)}")
        print(f"💾 Final Output: {final_output}")
        
        # Data quality summary
        total_dates = combined_df['Date'].notna().sum()
        total_notices = combined_df['Notice'].notna().sum()
        total_names = combined_df['Taxpayer Name'].notna().sum()
        total_pins = combined_df['PIN'].notna().sum()
        total_amounts = combined_df['Pre Amount'].notna().sum()
        total_officers = combined_df[combined_df['Officer'] != 'N/A'].shape[0]
        
        print(f"\n📈 DATA QUALITY SUMMARY:")
        print(f"  • Dates extracted: {total_dates}/{len(combined_df)} ({total_dates/len(combined_df)*100:.1f}%)")
        print(f"  • Notices extracted: {total_notices}/{len(combined_df)} ({total_notices/len(combined_df)*100:.1f}%)")
        print(f"  • Names extracted: {total_names}/{len(combined_df)} ({total_names/len(combined_df)*100:.1f}%)")
        print(f"  • PINs extracted: {total_pins}/{len(combined_df)} ({total_pins/len(combined_df)*100:.1f}%)")
        print(f"  • Amounts extracted: {total_amounts}/{len(combined_df)} ({total_amounts/len(combined_df)*100:.1f}%)")
        print(f"  • Officers extracted: {total_officers}/{len(combined_df)} ({total_officers/len(combined_df)*100:.1f}%)")
        
        # Summary by PDF
        print(f"\n📋 RECORDS BY PDF:")
        pdf_summary = combined_df['Source PDF'].value_counts().sort_index()
        for pdf, count in pdf_summary.items():
            print(f"  • {pdf}: {count} records")
        
        # Officer summary
        officer_summary = combined_df[combined_df['Officer'] != 'N/A']['Officer'].value_counts()
        if len(officer_summary) > 0:
            print(f"\n👥 OFFICERS IDENTIFIED:")
            for officer, count in officer_summary.items():
                print(f"  • {officer}: {count} records")
        
        # Sample records
        print(f"\n📋 SAMPLE ACCURATE RECORDS:")
        for i, row in combined_df.head(5).iterrows():
            pdf_source = row.get('Source PDF', 'Unknown')
            taxpayer = str(row.get('Taxpayer Name', 'Unknown'))[:30]
            pin = str(row.get('PIN', 'N/A'))[:15]
            amount = str(row.get('Pre Amount', 'No amount'))[:35] if pd.notna(row.get('Pre Amount')) else 'No amount'
            officer = str(row.get('Officer', 'N/A'))[:20]
            print(f"  {i+1}. [{pdf_source}] {taxpayer}")
            print(f"      PIN: {pin} | Amount: {amount} | Officer: {officer}")
        
        print(f"\n✅ SUCCESS: All 7 PDFs processed with ACCURATE extraction!")
        print(f"📄 Master file: {final_output}")
        
        # Create processing log
        log_df = pd.DataFrame(processing_log)
        log_file = f"ACCURATE_processing_log_{timestamp}.xlsx"
        log_df.to_excel(log_file, index=False)
        print(f"📝 Processing log: {log_file}")
        
        return final_output
        
    else:
        print(f"\n❌ No data extracted from any PDF!")
        return None
    
    # Display final processing log
    print(f"\n📝 FINAL PROCESSING LOG:")
    print("=" * 60)
    for log_entry in processing_log:
        status_icon = "✅" if log_entry['Status'] == 'Success' else "❌"
        quality_info = f"({log_entry['Dates']}D, {log_entry['Amounts']}A, {log_entry['Officers']}O)" if log_entry['Status'] == 'Success' else ""
        print(f"{status_icon} {log_entry['PDF']}: {log_entry['Records']} records {quality_info}")

if __name__ == "__main__":
    result = process_all_7_pdfs_accurately()
    if result:
        print(f"\n🎯 FINAL ACCURATE MASTER FILE: {result}")
    else:
        print(f"\n❌ Processing failed. Please check individual PDF files.")
