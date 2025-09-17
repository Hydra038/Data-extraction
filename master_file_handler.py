#!/usr/bin/env python3
"""
Master Combined File Handler
Easy interface to work with your combined KRA tax notice data
"""

import pandas as pd
import os
from datetime import datetime

def load_master_file():
    """Load the master combined file"""
    master_file = 'FINAL_ALL_7_PDFS_COMBINED_20250916_153920.xlsx'
    
    if not os.path.exists(master_file):
        print(f"❌ Master file not found: {master_file}")
        print("Available files:")
        for f in os.listdir('.'):
            if f.endswith('.xlsx') and 'FINAL_ALL' in f:
                print(f"  • {f}")
        return None
    
    try:
        df = pd.read_excel(master_file)
        print(f"✅ Loaded master file: {master_file}")
        print(f"📊 Total records: {len(df)}")
        return df
    except Exception as e:
        print(f"❌ Error loading file: {str(e)}")
        return None

def display_summary(df):
    """Display comprehensive summary of the data"""
    print("\n" + "="*60)
    print("📊 MASTER DATA SUMMARY")
    print("="*60)
    
    print(f"📄 Total Records: {len(df)}")
    print(f"📋 Columns: {list(df.columns)}")
    
    print(f"\n🏢 RECORDS BY PDF:")
    pdf_summary = df['Source PDF'].value_counts().sort_index()
    for pdf, count in pdf_summary.items():
        print(f"  • {pdf}: {count} records")
    
    print(f"\n👥 OFFICERS IDENTIFIED:")
    officer_summary = df['Officer'].value_counts()
    for officer, count in officer_summary.items():
        clean_officer = str(officer).replace('\n', ' ').strip()
        if len(clean_officer) > 40:
            clean_officer = clean_officer[:37] + "..."
        print(f"  • {clean_officer}: {count} records")
    
    print(f"\n💰 TAX AMOUNTS:")
    records_with_amounts = df['Pre Amount'].notna().sum()
    multi_year_records = df['Pre Amount'].astype(str).str.contains(r'\|', na=False).sum()
    print(f"  • Records with amounts: {records_with_amounts}/{len(df)}")
    print(f"  • Multi-year records: {multi_year_records}")
    
    print(f"\n📅 DATE COVERAGE:")
    date_records = df['Date'].notna().sum()
    print(f"  • Records with dates: {date_records}/{len(df)}")
    
    print(f"\n🔢 PIN COVERAGE:")
    pin_records = df['PIN'].notna().sum()
    print(f"  • Records with PINs: {pin_records}/{len(df)}")

def search_by_pdf(df, pdf_name):
    """Search records by PDF source"""
    if pdf_name not in df['Source PDF'].values:
        print(f"❌ PDF '{pdf_name}' not found.")
        print("Available PDFs:")
        for pdf in sorted(df['Source PDF'].unique()):
            print(f"  • {pdf}")
        return None
    
    filtered_df = df[df['Source PDF'] == pdf_name]
    print(f"\n📄 RECORDS FROM {pdf_name}")
    print("-" * 50)
    print(f"Total records: {len(filtered_df)}")
    
    for i, row in filtered_df.iterrows():
        name = str(row['Taxpayer Name'])[:30] if pd.notna(row['Taxpayer Name']) else 'Unknown'
        pin = str(row['PIN']) if pd.notna(row['PIN']) else 'N/A'
        amount = str(row['Pre Amount'])[:40] if pd.notna(row['Pre Amount']) else 'No amount'
        officer = str(row['Officer']).replace('\n', ' ')[:30] if pd.notna(row['Officer']) else 'N/A'
        print(f"{i+1:2d}. {name} | PIN: {pin} | Amount: {amount} | Officer: {officer}")
    
    return filtered_df

def search_by_officer(df, officer_name):
    """Search records by officer"""
    # Partial matching for officer names
    mask = df['Officer'].str.contains(officer_name, case=False, na=False)
    filtered_df = df[mask]
    
    if len(filtered_df) == 0:
        print(f"❌ No records found for officer containing '{officer_name}'")
        print("Available officers:")
        for officer in df['Officer'].unique():
            if pd.notna(officer):
                clean_officer = str(officer).replace('\n', ' ').strip()[:50]
                print(f"  • {clean_officer}")
        return None
    
    print(f"\n👤 RECORDS FOR OFFICER CONTAINING '{officer_name}'")
    print("-" * 60)
    print(f"Total records: {len(filtered_df)}")
    
    for i, row in filtered_df.iterrows():
        pdf = row['Source PDF']
        name = str(row['Taxpayer Name'])[:25] if pd.notna(row['Taxpayer Name']) else 'Unknown'
        amount = str(row['Pre Amount'])[:35] if pd.notna(row['Pre Amount']) else 'No amount'
        print(f"{i+1:2d}. [{pdf}] {name} | Amount: {amount}")
    
    return filtered_df

def export_filtered_data(df, filename_suffix="filtered"):
    """Export filtered data to new Excel file"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"master_data_{filename_suffix}_{timestamp}.xlsx"
    
    df.to_excel(output_file, index=False, engine='openpyxl')
    print(f"💾 Exported {len(df)} records to: {output_file}")
    return output_file

def interactive_menu(df):
    """Interactive menu for working with the data"""
    while True:
        print("\n" + "="*50)
        print("🔍 MASTER DATA EXPLORER")
        print("="*50)
        print("1. Display full summary")
        print("2. Search by PDF (input1.pdf, input2.pdf, etc.)")
        print("3. Search by officer name")
        print("4. Export all data to new file")
        print("5. Show sample records")
        print("6. Exit")
        
        choice = input("\nEnter your choice (1-6): ").strip()
        
        if choice == '1':
            display_summary(df)
        
        elif choice == '2':
            pdf_name = input("Enter PDF name (e.g., input1.pdf): ").strip()
            result = search_by_pdf(df, pdf_name)
            if result is not None and len(result) > 0:
                export_choice = input("\nExport these records? (y/n): ").strip().lower()
                if export_choice == 'y':
                    export_filtered_data(result, f"from_{pdf_name.replace('.pdf', '')}")
        
        elif choice == '3':
            officer_name = input("Enter officer name (partial match): ").strip()
            result = search_by_officer(df, officer_name)
            if result is not None and len(result) > 0:
                export_choice = input("\nExport these records? (y/n): ").strip().lower()
                if export_choice == 'y':
                    export_filtered_data(result, f"officer_{officer_name.replace(' ', '_')}")
        
        elif choice == '4':
            export_filtered_data(df, "complete_master_copy")
        
        elif choice == '5':
            print(f"\n📋 SAMPLE RECORDS (First 10):")
            print("-" * 80)
            sample_df = df.head(10)
            for i, row in sample_df.iterrows():
                pdf = row['Source PDF']
                name = str(row['Taxpayer Name'])[:20] if pd.notna(row['Taxpayer Name']) else 'Unknown'
                pin = str(row['PIN'])[:15] if pd.notna(row['PIN']) else 'N/A'
                amount = str(row['Pre Amount'])[:25] if pd.notna(row['Pre Amount']) else 'No amount'
                print(f"{i+1:2d}. [{pdf}] {name} | PIN: {pin} | Amount: {amount}")
        
        elif choice == '6':
            print("👋 Thank you for using Master Data Explorer!")
            break
        
        else:
            print("❌ Invalid choice. Please enter 1-6.")

def main():
    """Main function"""
    print("🚀 MASTER COMBINED FILE HANDLER")
    print("="*50)
    
    # Load the master file
    df = load_master_file()
    if df is None:
        return
    
    # Show initial summary
    display_summary(df)
    
    # Start interactive menu
    interactive_menu(df)

if __name__ == "__main__":
    main()
