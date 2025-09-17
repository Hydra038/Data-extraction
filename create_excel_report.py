#!/usr/bin/env python3
"""
Quick Excel Export and Analysis for Master Combined File
"""

import pandas as pd
import os
from datetime import datetime

def create_summary_report():
    """Create a comprehensive summary report in Excel"""
    
    # Load the master file
    master_file = 'FINAL_ALL_7_PDFS_COMBINED_20250916_153920.xlsx'
    
    if not os.path.exists(master_file):
        print(f"❌ Master file not found: {master_file}")
        return
    
    df = pd.read_excel(master_file)
    
    # Create a workbook with multiple sheets
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"MASTER_ANALYSIS_REPORT_{timestamp}.xlsx"
    
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        
        # Sheet 1: Complete Data
        df.to_excel(writer, sheet_name='All_Records', index=False)
        
        # Sheet 2: Summary by PDF
        pdf_summary = df.groupby('Source PDF').agg({
            'Taxpayer Name': 'count',
            'PIN': 'nunique',
            'Pre Amount': lambda x: x.notna().sum(),
            'Officer': lambda x: x.nunique()
        }).rename(columns={
            'Taxpayer Name': 'Total_Records',
            'PIN': 'Unique_PINs',
            'Pre Amount': 'Records_with_Amounts',
            'Officer': 'Unique_Officers'
        })
        pdf_summary.to_excel(writer, sheet_name='Summary_by_PDF')
        
        # Sheet 3: Officer Analysis
        officer_summary = df.groupby('Officer').agg({
            'Taxpayer Name': 'count',
            'Source PDF': lambda x: ', '.join(sorted(x.unique())),
            'Pre Amount': lambda x: x.notna().sum()
        }).rename(columns={
            'Taxpayer Name': 'Total_Records',
            'Source PDF': 'Source_PDFs',
            'Pre Amount': 'Records_with_Amounts'
        }).sort_values('Total_Records', ascending=False)
        officer_summary.to_excel(writer, sheet_name='Officer_Analysis')
        
        # Sheet 4: Records with Multi-Year Amounts
        multi_year_mask = df['Pre Amount'].astype(str).str.contains(r'\|', na=False)
        multi_year_df = df[multi_year_mask][['Source PDF', 'Taxpayer Name', 'PIN', 'Pre Amount', 'Officer']]
        multi_year_df.to_excel(writer, sheet_name='Multi_Year_Records', index=False)
        
        # Sheet 5: Records by Input PDF
        for pdf in sorted(df['Source PDF'].unique()):
            pdf_data = df[df['Source PDF'] == pdf][['Date', 'Notice', 'Taxpayer Name', 'PIN', 'Pre Amount', 'Officer']]
            sheet_name = pdf.replace('.pdf', '').replace('input', 'Input_')
            pdf_data.to_excel(writer, sheet_name=sheet_name, index=False)
    
    print(f"✅ Created comprehensive report: {output_file}")
    
    # Display summary
    print(f"\n📊 REPORT CONTENTS:")
    print(f"📄 All_Records: {len(df)} complete records")
    print(f"📊 Summary_by_PDF: Analysis by source PDF")
    print(f"👥 Officer_Analysis: Records grouped by officer")
    print(f"📅 Multi_Year_Records: {multi_year_mask.sum()} records with multi-year amounts")
    print(f"📁 Individual PDF sheets: 7 separate sheets for each input PDF")
    
    return output_file

def open_excel_file(filename):
    """Open Excel file in default application"""
    try:
        if os.name == 'nt':  # Windows
            os.startfile(filename)
        elif os.name == 'posix':  # macOS and Linux
            os.system(f'open "{filename}"')
        print(f"📖 Opening {filename} in Excel...")
    except Exception as e:
        print(f"❌ Could not open file automatically: {str(e)}")
        print(f"💡 Please manually open: {filename}")

def main():
    """Main function"""
    print("📊 MASTER FILE EXCEL REPORT GENERATOR")
    print("=" * 50)
    
    # Create the comprehensive report
    report_file = create_summary_report()
    
    if report_file:
        print(f"\n🎯 Your master data is now available in multiple formats:")
        print(f"📄 Original: FINAL_ALL_7_PDFS_COMBINED_20250916_153920.xlsx")
        print(f"📊 Analysis Report: {report_file}")
        
        # Ask if user wants to open the file
        choice = input(f"\nWould you like to open the analysis report in Excel? (y/n): ").strip().lower()
        if choice == 'y':
            open_excel_file(report_file)
        
        print(f"\n✅ All files are ready for use!")
        print(f"💡 You can find all files in: C:/Users/wisem/OneDrive/Desktop/Data Extraction/")

if __name__ == "__main__":
    main()
