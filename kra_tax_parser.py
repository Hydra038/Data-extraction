# kra_tax_parser.py
import os
import re
import pandas as pd
from pathlib import Path

def parse_kra_tax_notice(text, page_num):
    """
    Parse Kenya Revenue Authority tax notice text to extract specific fields
    """
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    record = {}
    
    # Extract Date (from the first line that has a date pattern)
    date_pattern = r'(\d{1,2}[A-Z]*\s+[A-Za-z]+,?\s+\d{4})'
    for line in lines:
        date_match = re.search(date_pattern, line)
        if date_match:
            record['Date'] = date_match.group(1).strip()
            break
    
    # Extract PIN (format: PIN: XXXXXXXXX)
    pin_pattern = r'PIN:\s*([A-Z0-9]+)'
    for line in lines:
        pin_match = re.search(pin_pattern, line, re.IGNORECASE)
        if pin_match:
            record['PIN'] = pin_match.group(1).strip()
            break
    
    # Extract Taxpayer Name (usually the line after PIN line)
    pin_line_idx = -1
    for i, line in enumerate(lines):
        if re.search(pin_pattern, line, re.IGNORECASE):
            pin_line_idx = i
            break
    
    if pin_line_idx >= 0 and pin_line_idx + 1 < len(lines):
        # The taxpayer name is usually on the next line
        taxpayer_line = lines[pin_line_idx + 1]
        # Clean up common OCR artifacts
        taxpayer_name = re.sub(r'^[,\s]*', '', taxpayer_line)  # Remove leading commas/spaces
        taxpayer_name = re.sub(r'[,\s]*$', '', taxpayer_name)  # Remove trailing commas/spaces
        record['Taxpayer Name'] = taxpayer_name
    
    # Extract Notice type (RE: line)
    notice_pattern = r'RE:\s*(.+?)(?:\n|$)'
    for line in lines:
        if line.startswith('RE:'):
            # Extract the notice subject, clean it up
            notice_text = line.replace('RE:', '').strip()
            # Often the notice continues on the next line
            current_idx = lines.index(line)
            if current_idx + 1 < len(lines):
                next_line = lines[current_idx + 1]
                if not next_line.startswith(('PROCEDURES', 'KRA', 'Dear')):
                    notice_text += ' ' + next_line
            record['Notice'] = notice_text
            break
    
    # Extract amounts from the computation table
    # Look for patterns like "Corporate Tax(30%)" followed by amounts
    amounts = []
    
    # Pattern for tax amounts
    amount_patterns = [
        r'Corporate Tax\(30%\)\s+([0-9,]+\.?\d*)',
        r'([0-9,]+\.?\d+)\s*$',  # Numbers at end of line
    ]
    
    # Look for the computation section
    in_computation = False
    computation_lines = []
    
    for line in lines:
        if 'computation below' in line.lower() or 'year' in line.lower():
            in_computation = True
            continue
        if in_computation:
            if re.search(r'\d+,?\d*\.?\d+', line):  # Line contains numbers
                computation_lines.append(line)
            if 'Tulipe Ushuru' in line:  # End of document
                break
    
    # Extract pre and final amounts from computation
    pre_amount = ""
    final_amount = ""
    
    for line in computation_lines:
        # Look for Corporate Tax line
        if 'Corporate Tax' in line or 'Tax(30%)' in line:
            numbers = re.findall(r'[\d,]+\.?\d*', line)
            if numbers:
                pre_amount = numbers[-1]  # Last number on the line
        
        # Look for final total (usually the last significant amount)
        if re.match(r'^\s*[\d,]+\.?\d+\s*\|\s*[\d,]+\.?\d+\s*$', line):
            numbers = re.findall(r'[\d,]+\.?\d*', line)
            if len(numbers) >= 2:
                final_amount = numbers[-1]  # Last number
    
    if pre_amount:
        record['Pre Amount'] = pre_amount
    if final_amount:
        record['Final Amount'] = final_amount
    
    # Officer field - look for contact information or signature
    officer_patterns = [
        r'([A-Z][a-z]+\s+[A-Z][a-z]+)\s+on\s+phone',
        r'Regards,\s*([A-Z][a-z]+\s+[A-Z][a-z]+)',
    ]
    
    for line in lines:
        for pattern in officer_patterns:
            officer_match = re.search(pattern, line)
            if officer_match:
                record['Officer'] = officer_match.group(1)
                break
        if 'Officer' in record:
            break
    
    # Add page reference
    record['Source Page'] = page_num
    
    return record

def process_all_extracted_text():
    """
    Process all extracted text files to create structured records
    """
    text_dir = "extracted_text"
    records = []
    
    if not os.path.exists(text_dir):
        print(f"Error: {text_dir} directory not found")
        return []
    
    # Get all text files
    text_files = sorted([f for f in os.listdir(text_dir) if f.startswith('page_') and f.endswith('.txt')])
    
    print(f"Processing {len(text_files)} text files...")
    
    for filename in text_files:
        if filename == 'all_pages_combined.txt':
            continue
            
        filepath = os.path.join(text_dir, filename)
        page_num = int(filename.replace('page_', '').replace('.txt', ''))
        
        print(f"Processing {filename}...")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # Skip the header line
        if text.startswith('=== PAGE'):
            text = text.split('\n', 2)[2] if '\n' in text else text
        
        record = parse_kra_tax_notice(text, page_num)
        
        # Only add record if it has essential fields
        if record.get('PIN') or record.get('Taxpayer Name'):
            records.append(record)
            print(f"  ✓ Extracted record: {record.get('Taxpayer Name', 'Unknown')} (PIN: {record.get('PIN', 'N/A')})")
        else:
            print(f"  ⚠ No valid record found in {filename}")
    
    return records

def save_improved_results(records):
    """
    Save the improved parsing results
    """
    if not records:
        print("No records to save")
        return
    
    # Ensure all records have the required columns
    columns = ["Date", "Notice", "Taxpayer Name", "PIN", "Pre Amount", "Final Amount", "Officer", "Source Page"]
    
    for record in records:
        for col in columns:
            if col not in record:
                record[col] = ""
    
    # Create DataFrame
    df = pd.DataFrame(records, columns=columns)
    
    # Save to Excel
    output_file = "kra_tax_notices_extracted.xlsx"
    df.to_excel(output_file, index=False)
    
    print(f"✓ Saved {len(records)} records to: {output_file}")
    
    # Print summary
    print(f"\nExtracted Records Summary:")
    print(f"{'='*50}")
    for i, record in enumerate(records, 1):
        print(f"Record {i}:")
        print(f"  Taxpayer: {record.get('Taxpayer Name', 'N/A')}")
        print(f"  PIN: {record.get('PIN', 'N/A')}")
        print(f"  Date: {record.get('Date', 'N/A')}")
        print(f"  Pre Amount: {record.get('Pre Amount', 'N/A')}")
        print(f"  Final Amount: {record.get('Final Amount', 'N/A')}")
        print(f"  Source Page: {record.get('Source Page', 'N/A')}")
        print()
    
    return output_file

def main():
    print("=== KRA TAX NOTICE PARSER ===")
    print("Processing extracted text files...")
    
    # Process all extracted text
    records = process_all_extracted_text()
    
    if records:
        # Save improved results
        output_file = save_improved_results(records)
        print(f"\n✓ Processing complete!")
        print(f"Found {len(records)} tax notices")
        print(f"Output saved to: {output_file}")
    else:
        print("❌ No valid records found")
        print("Make sure you have run the OCR extraction first")

if __name__ == "__main__":
    main()
