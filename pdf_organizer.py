#!/usr/bin/env python3
"""
Multi-PDF Organizer and Processor
Helps organize OCR extractions from multiple PDFs
"""

import os
import pandas as pd
from datetime import datetime
import glob

def organize_pdf_extractions():
    """
    Guide for organizing multiple PDF extractions
    """
    print("📁 MULTI-PDF EXTRACTION ORGANIZER")
    print("=" * 50)
    
    # Check current setup
    pdf_files = glob.glob("*.pdf")
    print(f"PDFs found: {len(pdf_files)}")
    for i, pdf in enumerate(pdf_files, 1):
        size_mb = os.path.getsize(pdf) / (1024 * 1024)
        print(f"  {i}. {pdf} ({size_mb:.1f} MB)")
    
    print(f"\n📋 STEP-BY-STEP GUIDE:")
    print("=" * 50)
    
    print("🔄 OPTION 1: Process One PDF at a Time")
    print("1. Move only ONE PDF to the directory")
    print("2. Rename it to 'input.pdf'") 
    print("3. Run: python improved_kra_parser.py")
    print("4. Rename the output Excel file (e.g., 'pdf1_results.xlsx')")
    print("5. Move the PDF out and repeat with next PDF")
    print()
    
    print("🔄 OPTION 2: Batch Process (Advanced)")
    print("1. Create folders for each PDF:")
    for i in range(1, 8):
        print(f"   mkdir pdf{i}_extracted")
    print("2. Extract OCR text for each PDF into its folder")
    print("3. Run the batch processor")
    print()
    
    # Look for existing result files
    result_files = glob.glob("*kra*tax*.xlsx")
    if result_files:
        print("📊 EXISTING RESULT FILES:")
        for file in result_files:
            print(f"  • {file}")
        
        print(f"\n🔗 Would you like to combine existing files?")
        return combine_existing_files(result_files)

def combine_existing_files(excel_files):
    """Combine multiple Excel files into one"""
    all_data = []
    
    print(f"\n📊 COMBINING {len(excel_files)} EXCEL FILES")
    print("=" * 50)
    
    for i, file in enumerate(excel_files, 1):
        try:
            df = pd.read_excel(file)
            # Add source file column
            df['Original File'] = file
            all_data.append(df)
            print(f"  ✅ {i}. {file} - {len(df)} records")
        except Exception as e:
            print(f"  ❌ {i}. {file} - Error: {e}")
    
    if all_data:
        # Combine all dataframes
        combined_df = pd.concat(all_data, ignore_index=True)
        
        # Save combined file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"MASTER_combined_all_pdfs_{timestamp}.xlsx"
        combined_df.to_excel(output_file, index=False, engine='openpyxl')
        
        # Display summary
        print(f"\n🎉 COMBINATION COMPLETE!")
        print("=" * 50)
        print(f"📊 Total Records: {len(combined_df)}")
        print(f"📁 Source Files: {len(excel_files)}")
        print(f"💾 Master File: {output_file}")
        
        # Summary by source
        if 'Original File' in combined_df.columns:
            print(f"\n📋 Records by Source File:")
            source_summary = combined_df['Original File'].value_counts()
            for source, count in source_summary.items():
                print(f"  • {source}: {count} records")
        
        # Officer summary
        if 'Officer' in combined_df.columns:
            officer_summary = combined_df['Officer'].value_counts()
            print(f"\n👥 Officers Found:")
            for officer, count in officer_summary.items():
                print(f"  • {officer}: {count} records")
        
        # Amount summary
        if 'Pre Amount' in combined_df.columns:
            records_with_amounts = combined_df['Pre Amount'].notna().sum()
            print(f"\n💰 Records with Amounts: {records_with_amounts}/{len(combined_df)}")
        
        print(f"\n✅ MASTER FILE CREATED: {output_file}")
        return output_file
    
    return None

def create_processing_script():
    """Create a simple script for processing PDFs one by one"""
    script_content = '''#!/usr/bin/env python3
"""
Simple PDF Processor - Process one PDF at a time
"""

import os
import sys

def process_single_pdf():
    """Process the current input.pdf file"""
    if not os.path.exists('input.pdf'):
        print("❌ No input.pdf found!")
        print("Please rename your PDF to 'input.pdf' and try again.")
        return
    
    print("🔄 Processing input.pdf...")
    
    # Run the improved parser
    os.system('python improved_kra_parser.py')
    
    # Find the latest output file
    import glob
    output_files = glob.glob('final_kra_tax_notices_*.xlsx')
    if output_files:
        latest_file = max(output_files)
        print(f"✅ Processing complete!")
        print(f"📄 Output file: {latest_file}")
        
        # Suggest renaming
        pdf_name = input("Enter a name for this batch (e.g., 'batch1', 'january'): ").strip()
        if pdf_name:
            new_name = f"{pdf_name}_tax_notices.xlsx"
            os.rename(latest_file, new_name)
            print(f"📁 Renamed to: {new_name}")
    else:
        print("❌ No output file found!")

if __name__ == "__main__":
    process_single_pdf()
'''
    
    with open('simple_pdf_processor.py', 'w') as f:
        f.write(script_content)
    
    print("📝 Created: simple_pdf_processor.py")
    print("   Use this to process PDFs one by one")

if __name__ == "__main__":
    organize_pdf_extractions()
    create_processing_script()
