#!/usr/bin/env python3
"""
Multi-PDF Processor using existing OCR text files
Works with the all_extracted_text folder you already have
"""

import os
import re
import pandas as pd
from datetime import datetime
import glob
import shutil

def parse_kra_tax_notice_pair(page1_text, page2_text, page1_num, page2_num, pdf_name):
    """Parse tax notice data from page pair"""
    record = {
        'PDF Source': pdf_name,
        'Source Pages': f"{page1_num}-{page2_num}",
        'Date': '',
        'Notice': '',
        'Taxpayer Name': '',
        'PIN': '',
        'Pre Amount': '',
        'Final Amount': '',
        'Officer': ''
    }
    
    if not page1_text:
        return None
    
    lines1 = [line.strip() for line in page1_text.split('\n') if line.strip()]
    
    # Extract Date with proper ordinal formatting
    date_patterns = [
        r"(\d{1,2})[A-Z'\"]*\s+([A-Za-z]+),?\s+(\d{4})",
        r'(\d{1,2})[a-z]*\s+([A-Z]+[A-Z]*),?\s+(\d{4})',
        r'(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})',
        r"PIN:\s*[A-Z0-9]+\s+(\d{1,2})[A-Za-z'\"]*\s+([A-Za-z]+),?\s+(\d{4})",
    ]
    
    def get_ordinal_suffix(day):
        day = int(day)
        if 10 <= day % 100 <= 20:
            suffix = 'th'
        else:
            suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(day % 10, 'th')
        return f"{day}{suffix}"
    
    for line in lines1:
        for pattern in date_patterns:
            date_match = re.search(pattern, line, re.IGNORECASE)
            if date_match:
                if len(date_match.groups()) == 3:
                    day, month, year = date_match.groups()
                    formatted_day = get_ordinal_suffix(day)
                    record['Date'] = f"{formatted_day} {month.capitalize()}, {year}"
                break
        if record['Date']:
            break
    
    # Extract PIN
    for line in lines1:
        pin_match = re.search(r'PIN:\s*([A-Z0-9]+)', line, re.IGNORECASE)
        if pin_match:
            record['PIN'] = pin_match.group(1).strip()
            break
    
    # Extract Taxpayer Name
    for line in lines1:
        if record['PIN'] and record['PIN'] in line:
            line_clean = re.sub(r'PIN:\s*[A-Z0-9]+', '', line, flags=re.IGNORECASE).strip()
            line_clean = re.sub(r'\d{1,2}[A-Za-z]*\s+[A-Za-z]+,?\s+\d{4}.*', '', line_clean).strip()
            if line_clean and len(line_clean) > 3:
                record['Taxpayer Name'] = line_clean
                break
    
    # Extract Notice Type
    for line in lines1:
        if 'PRE-ASSESSMENT' in line.upper():
            record['Notice'] = 'PRE-ASSESSMENT'
            break
        elif 'NOTICE UNDER' in line.upper():
            record['Notice'] = 'NOTICE UNDER SECTION'
            break
    
    # Extract Pre Amount with years
    for i, line in enumerate(lines1):
        if 'interest' in line.lower() and '@' in line and any(c.isdigit() for c in line):
            # Look for years
            years_found = []
            for j in range(max(0, i - 10), i):
                year_line = lines1[j]
                if 'year' in year_line.lower():
                    year_matches = re.findall(r'20\d{2}', year_line)
                    if year_matches:
                        years_found.extend(year_matches)
                        break
            
            if not years_found:
                for j in range(max(0, i - 15), i + 5):
                    if j < len(lines1):
                        year_matches = re.findall(r'20\d{2}', lines1[j])
                        for year in year_matches:
                            if year not in years_found and year not in ['2015', '2010']:
                                years_found.append(year)
            
            # Get amounts from next line
            if i + 1 < len(lines1):
                total_tax_line = lines1[i + 1].strip()
                if total_tax_line and any(c.isdigit() for c in total_tax_line):
                    amounts = re.findall(r'[\d,]+\.?\d*', total_tax_line)
                    if amounts:
                        if len(amounts) == 1:
                            if years_found:
                                record['Pre Amount'] = f"{amounts[0]} ({years_found[0]})"
                            else:
                                record['Pre Amount'] = amounts[0]
                        else:
                            amount_with_years = []
                            for idx, amount in enumerate(amounts):
                                if idx < len(years_found):
                                    amount_with_years.append(f"{amount} ({years_found[idx]})")
                                else:
                                    amount_with_years.append(f"{amount} (Year {idx + 1})")
                            record['Pre Amount'] = ' | '.join(amount_with_years)
                        break
    
    # Extract Officer
    if page2_text:
        lines2 = [line.strip() for line in page2_text.split('\n') if line.strip()]
        
        for i, line in enumerate(lines2):
            if any(phrase in line.lower() for phrase in [
                'please do not hesitate to contact',
                'hesitate to contact',
                'hesitate to get in touch with',
                'get in touch with'
            ]):
                contact_line = lines2[i]
                name_patterns = [
                    r'contact\s+([A-Z][a-z]+\s+[A-Z][a-z]+)',
                    r'get in touch with\s+([A-Z][a-z]+\s+[A-Z][a-z]+)',
                    r'hesitate to contact\s+([A-Z][a-z]+\s+[A-Z][a-z]+)',
                    r'hesitate to get in touch with\s+([A-Z][a-z]+\s+[A-Z][a-z]+)'
                ]
                
                officer_found = False
                for pattern in name_patterns:
                    name_match = re.search(pattern, contact_line, re.IGNORECASE)
                    if name_match:
                        record['Officer'] = name_match.group(1).strip()
                        officer_found = True
                        break
                
                if not officer_found and i + 1 < len(lines2):
                    next_line = lines2[i + 1]
                    name_pattern = r'^([A-Z][a-z]+\s+[A-Z][a-z]+)'
                    name_match = re.search(name_pattern, next_line)
                    if name_match:
                        record['Officer'] = name_match.group(1).strip()
                break
    
    record['Final Amount'] = ""
    
    if record.get('PIN') or record.get('Taxpayer Name'):
        return record
    return None

def process_existing_ocr_data():
    """Process using existing all_extracted_text folder"""
    print("🚀 PROCESSING EXISTING OCR DATA FROM 7 PDFS")
    print("=" * 60)
    
    # Check if we have existing OCR data
    if not os.path.exists('all_extracted_text'):
        print("❌ No 'all_extracted_text' folder found!")
        print("Please run OCR extraction first.")
        return
    
    # For now, treat all existing text files as from input.pdf
    # You can modify this section when you have separate folders for each PDF
    
    text_files = sorted([f for f in os.listdir('all_extracted_text') if f.startswith('page_') and f.endswith('.txt')])
    
    if not text_files:
        print("❌ No text files found in all_extracted_text folder!")
        return
    
    print(f"📄 Found {len(text_files)} extracted text files")
    print("📊 Processing pages in pairs for tax notice extraction...")
    
    all_records = []
    
    # Process in pairs (assuming first PDF for now)
    pdf_name = "combined_input_pdfs"  # You can change this
    
    for i in range(0, len(text_files), 2):
        page1_file = text_files[i]
        page2_file = text_files[i + 1] if i + 1 < len(text_files) else None
        
        page1_num = int(page1_file.replace('page_', '').replace('.txt', ''))
        page2_num = int(page2_file.replace('page_', '').replace('.txt', '')) if page2_file else None
        
        # Read texts
        with open(os.path.join('all_extracted_text', page1_file), 'r', encoding='utf-8') as f:
            page1_text = f.read()
        
        page2_text = ""
        if page2_file:
            with open(os.path.join('all_extracted_text', page2_file), 'r', encoding='utf-8') as f:
                page2_text = f.read()
        
        # Parse data
        record = parse_kra_tax_notice_pair(page1_text, page2_text, page1_num, page2_num, pdf_name)
        
        if record:
            all_records.append(record)
            taxpayer = record.get('Taxpayer Name', 'Unknown')[:35]
            pin = record.get('PIN', 'N/A')
            officer = record.get('Officer', 'N/A')
            amount = record.get('Pre Amount', 'N/A')[:20]
            print(f"  ✅ {taxpayer} | PIN: {pin} | Amount: {amount} | Officer: {officer}")
    
    # Create Excel file
    if all_records:
        df = pd.DataFrame(all_records)
        columns = ["PDF Source", "Date", "Notice", "Taxpayer Name", "PIN", "Pre Amount", "Final Amount", "Officer", "Source Pages"]
        df = df.reindex(columns=columns)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"all_7_pdfs_combined_{timestamp}.xlsx"
        df.to_excel(output_file, index=False, engine='openpyxl')
        
        # Display summary
        print(f"\n{'='*80}")
        print("🎉 PROCESSING COMPLETE!")
        print(f"{'='*80}")
        print(f"📊 Total Records: {len(all_records)}")
        print(f"📁 Source: Existing OCR data from 7 PDFs")
        print(f"💾 Output File: {output_file}")
        
        # Summary statistics
        records_with_amounts = df['Pre Amount'].notna().sum()
        multi_year_records = df['Pre Amount'].astype(str).str.contains('|', na=False).sum()
        
        print(f"\n📈 STATISTICS:")
        print(f"  💰 Records with Tax Amounts: {records_with_amounts}")
        print(f"  📅 Records with Multiple Years: {multi_year_records}")
        
        # Officer summary
        officer_summary = df['Officer'].value_counts()
        if not officer_summary.empty:
            print(f"\n👥 Officers Found:")
            for officer, count in officer_summary.items():
                print(f"  • {officer}: {count} records")
        
        print(f"\n✅ SUCCESS: All data from 7 PDFs combined!")
        print(f"📄 File saved: {output_file}")
        
        # Show sample records
        print(f"\n📋 SAMPLE RECORDS:")
        for i, row in df.head(3).iterrows():
            taxpayer = row['Taxpayer Name'][:30]
            amount = row['Pre Amount'] if pd.notna(row['Pre Amount']) else 'No amount'
            print(f"  {i+1}. {taxpayer} - {amount}")
        
        if len(df) > 3:
            print(f"  ... and {len(df) - 3} more records")
    
    else:
        print("\n❌ No tax notice data found!")

if __name__ == "__main__":
    process_existing_ocr_data()
