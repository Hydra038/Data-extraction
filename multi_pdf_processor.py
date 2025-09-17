#!/usr/bin/env python3
"""
Multi-PDF KRA Tax Notice Processor
Processes multiple PDF files and extracts all tax notice data into a single Excel file
"""

import os
import re
import pandas as pd
from datetime import datetime
import pdfplumber
import pytesseract
from PIL import Image
import glob

def setup_directories():
    """Create necessary directories for processing"""
    directories = ['pdf_files', 'extracted_texts', 'temp_images']
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
    return directories

def extract_text_from_pdf_ocr(pdf_path, output_dir):
    """Extract text from PDF using OCR and save to text files"""
    print(f"Processing PDF: {pdf_path}")
    
    # Get base filename without extension
    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    pdf_output_dir = os.path.join(output_dir, base_name)
    
    if not os.path.exists(pdf_output_dir):
        os.makedirs(pdf_output_dir)
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            total_pages = len(pdf.pages)
            print(f"  Found {total_pages} pages")
            
            for page_num, page in enumerate(pdf.pages, 1):
                print(f"  Processing page {page_num}/{total_pages}")
                
                # Convert page to image
                page_image = page.to_image(resolution=300)
                pil_image = page_image.original
                
                # Use OCR to extract text
                text = pytesseract.image_to_string(pil_image, lang='eng')
                
                # Save extracted text
                output_file = os.path.join(pdf_output_dir, f'page_{page_num:02d}.txt')
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(text)
                
                print(f"    Saved: {output_file}")
    
    except Exception as e:
        print(f"Error processing {pdf_path}: {str(e)}")
        return None
    
    return pdf_output_dir

def parse_kra_tax_notice_pair(page1_text, page2_text, page1_num, page2_num, pdf_name):
    """
    Parse a pair of pages (front and back of a tax notice) to extract structured data
    Returns a dictionary with extracted information
    """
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
        r"(\d{1,2})[A-Z'\"]*\s+([A-Za-z]+),?\s+(\d{4})",  # 15'H September, 2025
        r'(\d{1,2})[a-z]*\s+([A-Z]+[A-Z]*),?\s+(\d{4})',  # 15th SEPTEMBER, 2025
        r'(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})',  # 15 September, 2025
        r"PIN:\s*[A-Z0-9]+\s+(\d{1,2})[A-Za-z'\"]*\s+([A-Za-z]+),?\s+(\d{4})",  # After PIN
    ]
    
    def get_ordinal_suffix(day):
        """Add proper ordinal suffix to day"""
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
                else:
                    date_text = date_match.group(1).strip()
                    record['Date'] = date_text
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
            # Clean up the line and extract the name part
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
    
    # Extract Pre Amount from Total Tax row with year identification
    for i, line in enumerate(lines1):
        if 'interest' in line.lower() and '@' in line and any(c.isdigit() for c in line):
            # Look for year information in previous lines
            years_found = []
            for j in range(max(0, i - 10), i):
                year_line = lines1[j]
                if 'year' in year_line.lower():
                    year_matches = re.findall(r'20\d{2}', year_line)
                    if year_matches:
                        years_found.extend(year_matches)
                        break
            
            # If no years found in year line, look for years in computation area
            if not years_found:
                for j in range(max(0, i - 15), i + 5):
                    if j < len(lines1):
                        year_matches = re.findall(r'20\d{2}', lines1[j])
                        for year in year_matches:
                            if year not in years_found and year not in ['2015', '2010']:
                                years_found.append(year)
            
            # Check the next line for Total Tax amount(s)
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
    
    # Parse second page for officer information
    if page2_text:
        lines2 = [line.strip() for line in page2_text.split('\n') if line.strip()]
        
        # Extract Officer from contact line - handle different variations
        for i, line in enumerate(lines2):
            if any(phrase in line.lower() for phrase in [
                'please do not hesitate to contact',
                'hesitate to contact',
                'hesitate to get in touch with',
                'get in touch with'
            ]):
                # First, try to extract name directly from the contact line itself
                contact_line = lines2[i]
                
                # Look for patterns like "contact Brian Kipruto"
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
                
                # If not found in contact line, check the next line
                if not officer_found and i + 1 < len(lines2):
                    next_line = lines2[i + 1]
                    name_pattern = r'^([A-Z][a-z]+\s+[A-Z][a-z]+)'
                    name_match = re.search(name_pattern, next_line)
                    if name_match:
                        record['Officer'] = name_match.group(1).strip()
                    else:
                        name_pattern = r'([A-Z][a-z]+\s+[A-Z][a-z]+)'
                        name_matches = re.findall(name_pattern, next_line)
                        if name_matches:
                            for name in name_matches:
                                if not any(word in name.lower() for word in ['phone', 'number', 'email', 'kenya', 'revenue']):
                                    record['Officer'] = name.strip()
                                    break
                break
    
    # Final Amount - leave empty as requested
    record['Final Amount'] = ""
    
    # Only return record if it has essential information
    if record.get('PIN') or record.get('Taxpayer Name'):
        return record
    return None

def process_extracted_texts(extracted_dir):
    """Process all extracted text files and return list of records"""
    all_records = []
    
    # Get all PDF subdirectories
    pdf_dirs = [d for d in os.listdir(extracted_dir) if os.path.isdir(os.path.join(extracted_dir, d))]
    
    for pdf_name in pdf_dirs:
        pdf_dir = os.path.join(extracted_dir, pdf_name)
        print(f"\nProcessing extracted texts from: {pdf_name}")
        
        # Get all text files for this PDF
        text_files = sorted([f for f in os.listdir(pdf_dir) if f.startswith('page_') and f.endswith('.txt')])
        
        if not text_files:
            print(f"  No text files found in {pdf_dir}")
            continue
        
        print(f"  Found {len(text_files)} text files")
        
        # Process pages in pairs (1-2, 3-4, 5-6, etc.)
        for i in range(0, len(text_files), 2):
            page1_file = text_files[i]
            page2_file = text_files[i + 1] if i + 1 < len(text_files) else None
            
            page1_num = int(page1_file.replace('page_', '').replace('.txt', ''))
            page2_num = int(page2_file.replace('page_', '').replace('.txt', '')) if page2_file else None
            
            # Read page texts
            with open(os.path.join(pdf_dir, page1_file), 'r', encoding='utf-8') as f:
                page1_text = f.read()
            
            page2_text = ""
            if page2_file:
                with open(os.path.join(pdf_dir, page2_file), 'r', encoding='utf-8') as f:
                    page2_text = f.read()
            
            # Parse the pair
            record = parse_kra_tax_notice_pair(page1_text, page2_text, page1_num, page2_num, pdf_name)
            
            if record:
                all_records.append(record)
                taxpayer = record.get('Taxpayer Name', 'Unknown')[:40]
                pin = record.get('PIN', 'N/A')
                officer = record.get('Officer', 'N/A')
                print(f"    ✓ Extracted: {taxpayer} (PIN: {pin}) - Officer: {officer}")
            else:
                print(f"    ✗ No valid data found in pages {page1_num}-{page2_num or 'N/A'}")
    
    return all_records

def main():
    """Main function to process multiple PDFs"""
    print("=== MULTI-PDF KRA TAX NOTICE PROCESSOR ===")
    print("This script processes multiple PDF files and combines all data into one Excel file.")
    print()
    
    # Setup directories
    setup_directories()
    
    # Look for PDF files
    pdf_files = glob.glob("*.pdf")
    
    if not pdf_files:
        print("❌ No PDF files found in the current directory!")
        print("Please place your PDF files in the same directory as this script.")
        return
    
    print(f"📁 Found {len(pdf_files)} PDF file(s):")
    for i, pdf_file in enumerate(pdf_files, 1):
        print(f"  {i}. {pdf_file}")
    print()
    
    # Ask user which PDFs to process
    response = input("Process all PDFs? (y/n) or enter specific numbers (e.g., 1,3): ").strip().lower()
    
    if response == 'y' or response == 'yes':
        pdfs_to_process = pdf_files
    elif response == 'n' or response == 'no':
        print("Operation cancelled.")
        return
    else:
        try:
            indices = [int(x.strip()) - 1 for x in response.split(',')]
            pdfs_to_process = [pdf_files[i] for i in indices if 0 <= i < len(pdf_files)]
        except:
            print("Invalid input. Processing all PDFs.")
            pdfs_to_process = pdf_files
    
    if not pdfs_to_process:
        print("No valid PDFs selected.")
        return
    
    print(f"\n🔄 Processing {len(pdfs_to_process)} PDF(s)...")
    
    # Extract text from all PDFs
    extracted_dir = "extracted_texts"
    for pdf_file in pdfs_to_process:
        print(f"\n{'='*50}")
        extract_text_from_pdf_ocr(pdf_file, extracted_dir)
    
    # Process all extracted texts
    print(f"\n{'='*50}")
    print("📊 PARSING EXTRACTED DATA")
    all_records = process_extracted_texts(extracted_dir)
    
    if not all_records:
        print("❌ No tax notice data found in any PDF!")
        return
    
    # Create Excel file with all data
    df = pd.DataFrame(all_records)
    
    # Reorder columns
    columns = ["PDF Source", "Date", "Notice", "Taxpayer Name", "PIN", "Pre Amount", "Final Amount", "Officer", "Source Pages"]
    df = df.reindex(columns=columns)
    
    # Generate output filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"combined_kra_tax_notices_{timestamp}.xlsx"
    
    # Save to Excel
    df.to_excel(output_file, index=False, engine='openpyxl')
    
    # Display summary
    print(f"\n{'='*80}")
    print("📈 PROCESSING COMPLETE!")
    print(f"{'='*80}")
    print(f"📊 Total Records Extracted: {len(all_records)}")
    print(f"📁 PDFs Processed: {len(pdfs_to_process)}")
    print(f"💾 Output File: {output_file}")
    print()
    
    # Show summary by PDF
    pdf_summary = df['PDF Source'].value_counts()
    print("📋 Records by PDF:")
    for pdf_name, count in pdf_summary.items():
        print(f"  • {pdf_name}: {count} records")
    
    # Show summary by officer
    officer_summary = df['Officer'].value_counts()
    if not officer_summary.empty:
        print(f"\n👥 Records by Officer:")
        for officer, count in officer_summary.items():
            print(f"  • {officer}: {count} records")
    
    # Show records with amounts
    records_with_amounts = df['Pre Amount'].notna().sum()
    print(f"\n💰 Records with Tax Amounts: {records_with_amounts}/{len(all_records)}")
    
    print(f"\n✅ All data combined successfully in: {output_file}")

if __name__ == "__main__":
    main()
