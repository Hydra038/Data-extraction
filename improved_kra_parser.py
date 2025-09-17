# improved_kra_parser.py
import os
import re
import pandas as pd

def parse_kra_tax_notice_pair(page1_text, page2_text, page1_num, page2_num):
    """
    Parse a pair of pages (notice + continuation) to extract complete record
    """
    record = {}
    
    # Parse first page (main notice)
    if page1_text:
        lines1 = [line.strip() for line in page1_text.split('\n') if line.strip()]
        
        # Extract Date - improved patterns to catch all variations
        date_patterns = [
            r"(\d{1,2})[A-Z'\"]*\s+([A-Za-z]+),?\s+(\d{4})",  # 15'H September, 2025 or 15TH September, 2025
            r'(\d{1,2})[a-z]*\s+([A-Z]+[A-Z]*),?\s+(\d{4})',  # 15th SEPTEMBER, 2025
            r'(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})',  # 15 September, 2025
            r"PIN:\s*[A-Z0-9]+\s+(\d{1,2})[A-Za-z'\"]*\s+([A-Za-z]+),?\s+(\d{4})",  # After PIN with special chars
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
                        # Format with proper ordinal suffix
                        formatted_day = get_ordinal_suffix(day)
                        record['Date'] = f"{formatted_day} {month.capitalize()}, {year}"
                    else:
                        # Fallback for single group match
                        date_text = date_match.group(1).strip()
                        record['Date'] = date_text
                    break
            if 'Date' in record:
                break
        
        # Extract PIN
        pin_pattern = r'PIN:\s*([A-Z0-9]+)'
        for line in lines1:
            pin_match = re.search(pin_pattern, line, re.IGNORECASE)
            if pin_match:
                record['PIN'] = pin_match.group(1).strip()
                break
        
        # Extract Taxpayer Name (line after PIN)
        pin_line_idx = -1
        for i, line in enumerate(lines1):
            if re.search(pin_pattern, line, re.IGNORECASE):
                pin_line_idx = i
                break
        
        if pin_line_idx >= 0 and pin_line_idx + 1 < len(lines1):
            taxpayer_line = lines1[pin_line_idx + 1]
            taxpayer_name = re.sub(r'^[,\s]*', '', taxpayer_line)
            taxpayer_name = re.sub(r'[,\s]*$', '', taxpayer_name)
            if taxpayer_name and not taxpayer_name.startswith('P. O.'):
                record['Taxpayer Name'] = taxpayer_name
        
        # Extract Notice
        for line in lines1:
            if line.startswith('RE:'):
                notice_text = line.replace('RE:', '').strip()
                record['Notice'] = notice_text
                break
        
        # Extract Pre Amount (Total Tax from computation table)
        # Extract Pre Amount from Total Tax row (comes after Interest line)
        # Handle multiple years with multiple Total Tax amounts and year identification
        for i, line in enumerate(lines1):
            if 'interest' in line.lower() and '@' in line and any(c.isdigit() for c in line):
                # First, look for year information in previous lines
                years_found = []
                for j in range(max(0, i - 10), i):
                    year_line = lines1[j]
                    if 'year' in year_line.lower():
                        # Extract years from the year line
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
                                if year not in years_found and year not in ['2015', '2010']:  # Exclude common non-tax years
                                    years_found.append(year)
                
                # Check the next line for Total Tax amount(s)
                if i + 1 < len(lines1):
                    total_tax_line = lines1[i + 1].strip()
                    if total_tax_line and any(c.isdigit() for c in total_tax_line):
                        # Extract ALL amounts from the Total Tax line
                        amounts = re.findall(r'[\d,]+\.?\d*', total_tax_line)
                        if amounts:
                            if len(amounts) == 1:
                                # Single amount - use first year found or no year
                                if years_found:
                                    record['Pre Amount'] = f"{amounts[0]} ({years_found[0]})"
                                else:
                                    record['Pre Amount'] = amounts[0]
                            else:
                                # Multiple amounts - associate with years
                                amount_with_years = []
                                for idx, amount in enumerate(amounts):
                                    if idx < len(years_found):
                                        amount_with_years.append(f"{amount} ({years_found[idx]})")
                                    else:
                                        # If more amounts than years, use generic Year labels
                                        amount_with_years.append(f"{amount} (Year {idx + 1})")
                                record['Pre Amount'] = ' | '.join(amount_with_years)
                            break
                            break
    
    # Parse second page (officer information)
    if page2_text:
        lines2 = [line.strip() for line in page2_text.split('\n') if line.strip()]
        
        # Extract Officer from contact line - handle different variations
        contact_line_idx = -1
        for i, line in enumerate(lines2):
            if any(phrase in line.lower() for phrase in [
                'please do not hesitate to contact',
                'hesitate to contact',
                'hesitate to get in touch with',
                'get in touch with'
            ]):
                contact_line_idx = i
                break
        
        if contact_line_idx >= 0:
            # First, try to extract name directly from the contact line itself
            contact_line = lines2[contact_line_idx]
            
            # Look for patterns like "contact Brian Kipruto" or "get in touch with Brian Kipruto"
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
            if not officer_found and contact_line_idx + 1 < len(lines2):
                next_line = lines2[contact_line_idx + 1]
                # Extract the first proper name from the next line
                name_pattern = r'^([A-Z][a-z]+\s+[A-Z][a-z]+)'
                name_match = re.search(name_pattern, next_line)
                if name_match:
                    record['Officer'] = name_match.group(1).strip()
                else:
                    # Fallback: try to find any capitalized name in the line
                    name_pattern = r'([A-Z][a-z]+\s+[A-Z][a-z]+)'
                    name_matches = re.findall(name_pattern, next_line)
                    if name_matches:
                        # Take the first proper name found
                        for name in name_matches:
                            if not any(word in name.lower() for word in ['phone', 'number', 'email', 'kenya', 'revenue']):
                                record['Officer'] = name.strip()
                                break
    
    # Final Amount - leave empty as requested
    record['Final Amount'] = ""
    
    # Add source pages
    record['Source Page'] = f"{page1_num}-{page2_num}"
    
    # Only return record if it has essential information
    if record.get('PIN') or record.get('Taxpayer Name'):
        return record
    return None

def process_all_pages_in_pairs():
    """
    Process all extracted text files in pairs (odd pages with even pages)
    """
    text_dir = "all_extracted_text"
    records = []
    
    if not os.path.exists(text_dir):
        print(f"Error: {text_dir} directory not found")
        return []
    
    # Get all text files
    text_files = sorted([f for f in os.listdir(text_dir) if f.startswith('page_') and f.endswith('.txt')])
    
    print(f"Processing {len(text_files)} text files in pairs...")
    
    # Process pages in pairs (1-2, 3-4, 5-6, etc.)
    for i in range(0, len(text_files), 2):
        page1_file = text_files[i]
        page2_file = text_files[i + 1] if i + 1 < len(text_files) else None
        
        page1_num = int(page1_file.replace('page_', '').replace('.txt', ''))
        page2_num = int(page2_file.replace('page_', '').replace('.txt', '')) if page2_file else None
        
        print(f"Processing pair: {page1_file} + {page2_file if page2_file else 'None'}")
        
        # Read page 1
        with open(os.path.join(text_dir, page1_file), 'r', encoding='utf-8') as f:
            text1 = f.read()
        
        # Skip the header line
        if text1.startswith('=== PAGE'):
            text1 = text1.split('\n', 2)[2] if '\n' in text1 else text1
        
        # Read page 2 if exists
        text2 = ""
        if page2_file:
            with open(os.path.join(text_dir, page2_file), 'r', encoding='utf-8') as f:
                text2 = f.read()
            
            # Skip the header line
            if text2.startswith('=== PAGE'):
                text2 = text2.split('\n', 2)[2] if '\n' in text2 else text2
        
        # Parse the pair
        record = parse_kra_tax_notice_pair(text1, text2, page1_num, page2_num)
        
        if record:
            records.append(record)
            print(f"  [OK] Extracted: {record.get('Taxpayer Name', 'Unknown')} (PIN: {record.get('PIN', 'N/A')}) - Date: {record.get('Date', 'N/A')} - Officer: {record.get('Officer', 'N/A')}")
        else:
            print(f"  [WARN] No valid record found in pair {page1_num}-{page2_num if page2_num else 'None'}")
            # Debug: show why it failed
            if text1.strip():
                lines = [line.strip() for line in text1.split('\n') if line.strip()]
                print(f"    Debug - First few lines of page {page1_num}:")
                for line in lines[:5]:
                    print(f"      {line}")
            else:
                print(f"    Debug - Page {page1_num} has no text content")
    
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
    output_file = f"final_kra_tax_notices_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(output_file, index=False)
    
    print(f"[SUCCESS] Saved {len(records)} records to: {output_file}")
    
    # Print detailed summary
    print(f"\n{'='*80}")
    print(f"IMPROVED EXTRACTED RECORDS SUMMARY")
    print(f"{'='*80}")
    print(f"{'No.':<3} {'Taxpayer Name':<35} {'PIN':<15} {'Pre Amount':<12} {'Officer':<20}")
    print(f"{'-'*80}")
    
    for i, record in enumerate(records, 1):
        taxpayer = record.get('Taxpayer Name', 'N/A')[:34]
        pin = record.get('PIN', 'N/A')[:14]
        amount = record.get('Pre Amount', 'N/A')[:11]
        officer = record.get('Officer', 'N/A')[:19]
        print(f"{i:<3} {taxpayer:<35} {pin:<15} {amount:<12} {officer:<20}")
    
    return output_file

def main():
    print("=== IMPROVED KRA TAX NOTICE PARSER ===")
    print("Processing with adjustments:")
    print("- Extract Total Tax from computation table as Pre Amount")
    print("- Leave Final Amount empty")
    print("- Extract Officer from second page 'contact' line")
    print()
    
    # Process all pages in pairs
    records = process_all_pages_in_pairs()
    
    if records:
        # Save improved results
        output_file = save_improved_results(records)
        print(f"\n✅ PROCESSING COMPLETE!")
        print(f"Found {len(records)} tax notices with improved parsing")
        print(f"Output saved to: {output_file}")
    else:
        print("❌ No valid records found")
        print("Make sure you have run the OCR extraction first")

if __name__ == "__main__":
    main()
