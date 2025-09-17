import os
import re
import pandas as pd
from datetime import datetime

def extract_enhanced_kra_data():
    """Enhanced KRA data extraction with complete field filling"""
    print("ENHANCED KRA DATA EXTRACTION")
    
    records = []
    
    # Check if extracted text exists
    if not os.path.exists('all_extracted_text'):
        print("ERROR: No extracted text found")
        return []
    
    all_text_files = [f for f in os.listdir('all_extracted_text') if f.endswith('.txt')]
    
    if not all_text_files:
        print("ERROR: No text files found")
        return []
    
    print(f"Processing {len(all_text_files)} text files")
    
    # Read all text content
    all_content = ""
    page_contents = {}
    
    for txt_file in sorted(all_text_files):
        try:
            with open(f'all_extracted_text/{txt_file}', 'r', encoding='utf-8') as f:
                content = f.read()
                page_num = int(txt_file.replace('page_', '').replace('.txt', ''))
                page_contents[page_num] = content
                all_content += f"\n\n=== PAGE {page_num} ===\n\n" + content
        except Exception as e:
            print(f"Warning: Error reading {txt_file}: {e}")
            continue
    
    # Enhanced PIN pattern - stronger identifier
    pin_pattern = r'\b([A-Z]\w{9}[A-Z])\b'
    pins_found = re.findall(pin_pattern, all_content)
    unique_pins = list(set(pins_found))
    
    print(f"Found {len(unique_pins)} unique PINs")
    
    if not unique_pins:
        print("ERROR: No PINs found")
        return []
    
    for pin in unique_pins:
        record = {
            'Date': None,
            'Notice': None,
            'Taxpayer Name': None,
            'PIN': pin,
            'Pre Amount': None,
            'Final Amount': '',  # Always blank as requested
            'Officer': None
        }
        
        # Find text context around this PIN
        pin_contexts = []
        for page_num, content in page_contents.items():
            if pin in content:
                lines = content.split('\n')
                for i, line in enumerate(lines):
                    if pin in line:
                        # Get extended context: 15 lines before and after
                        start = max(0, i-15)
                        end = min(len(lines), i+16)
                        context = '\n'.join(lines[start:end])
                        pin_contexts.append((page_num, context, i))
        
        # Use the richest context
        best_context = ""
        for page_num, context, line_num in pin_contexts:
            if len(context) > len(best_context):
                best_context = context
        
        if best_context:
            # ENHANCED DATE EXTRACTION - Multiple comprehensive patterns
            date_patterns = [
                # Full month formats
                r'(\d{1,2}(?:st|nd|rd|th)?\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s*,?\s*\d{4})',
                r'(\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})',
                r'((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}\s*,?\s*\d{4})',
                # Abbreviated months
                r'(\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*\s*,?\s*\d{4})',
                # Uppercase months
                r'(\d{1,2}\s+(?:JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER)\s*,?\s*\d{4})',
                # Numeric formats
                r'(\d{1,2}\s*[/-]\s*\d{1,2}\s*[/-]\s*\d{2,4})',
                # With ordinals
                r'(\d{1,2}(?:TH|ST|ND|RD)?\s*(?:AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER)\s*,?\s*\d{4})'
            ]
            
            for pattern in date_patterns:
                dates = re.findall(pattern, best_context, re.IGNORECASE)
                if dates and not record['Date']:
                    # Clean and format the date
                    date_str = dates[0].strip()
                    date_str = re.sub(r'\s+', ' ', date_str)  # Normalize spaces
                    date_str = re.sub(r',\s*', ' ', date_str)  # Clean commas
                    record['Date'] = date_str
                    break
            
            # ENHANCED TAXPAYER NAME EXTRACTION
            # Look for names before PIN
            pin_line_patterns = [
                f'(.+?)\\s*\\({re.escape(pin)}\\)',  # Name (PIN)
                f'(.+?)\\s*{re.escape(pin)}',        # Name PIN
                f'(.+?)\\s*PIN:\\s*{re.escape(pin)}' # Name PIN:
            ]
            
            for pattern in pin_line_patterns:
                matches = re.findall(pattern, best_context, re.IGNORECASE)
                if matches and not record['Taxpayer Name']:
                    name_candidate = matches[0].strip()
                    # Clean up the name
                    name_candidate = re.sub(r'^.*?(?:PIN:|TAXPAYER:|NAME:|TO:|RE:)', '', name_candidate, flags=re.IGNORECASE).strip()
                    name_candidate = re.sub(r'[^\w\s&\-\.,()]', '', name_candidate).strip()
                    name_candidate = re.sub(r'\s+', ' ', name_candidate)
                    
                    if len(name_candidate) > 3 and not re.match(r'^\d+$', name_candidate):
                        record['Taxpayer Name'] = name_candidate.upper()
                        break
            
            # ENHANCED NOTICE EXTRACTION
            notice_patterns = [
                r'(?:NOTICE|Notice)\s+(?:NO\.?|NUMBER|#)?\s*([A-Z0-9\-/]+)',
                r'(?:RE:|Subject:)\s*(.+?)(?:under|dated|\n|$)',
                r'(NOTICE\s+UNDER\s+SECTION\s+\d+)',
                r'(TAX\s+COMPLIANCE\s+NOTICE)',
                r'(DEMAND\s+NOTICE)',
                r'(ASSESSMENT\s+NOTICE)',
                r'(SHOW\s+CAUSE\s+NOTICE)',
                r'NOTICE\s+(\w+)'
            ]
            
            for pattern in notice_patterns:
                notices = re.findall(pattern, best_context, re.IGNORECASE)
                if notices and not record['Notice']:
                    notice = notices[0].strip()
                    if len(notice) > 2:
                        record['Notice'] = notice
                        break
            
            # ENHANCED AMOUNT EXTRACTION with year context
            amount_patterns = [
                r'(?:Total\s+Tax|Tax\s+Due|Amount\s+Due|Total\s+Amount)\s*:?\s*(?:KSH|Ksh|KES)?\s*([\d,]+\.?\d{0,2})',
                r'(?:KSH|Ksh|KES)\s*([\d,]+\.?\d{0,2})',
                r'([\d,]+\.\d{2})\s*(?:as\s+tax|total|due)',
                r'\b([\d,]+\.\d{2})\b'
            ]
            
            amounts_found = []
            for pattern in amount_patterns:
                amounts = re.findall(pattern, best_context, re.IGNORECASE)
                for amount in amounts:
                    if '.' in amount or ',' in amount:  # Valid currency format
                        amounts_found.append(amount)
            
            if amounts_found:
                # Look for year context to pair with amounts
                years = re.findall(r'(20\d{2})', best_context)
                unique_years = list(set(years))
                
                if unique_years and len(amounts_found) <= len(unique_years):
                    # Pair amounts with years
                    amount_parts = []
                    for i, amount in enumerate(amounts_found[:3]):  # Limit to 3 amounts
                        if i < len(unique_years):
                            amount_parts.append(f"{amount} ({unique_years[i]})")
                        else:
                            amount_parts.append(amount)
                    record['Pre Amount'] = ' | '.join(amount_parts)
                else:
                    record['Pre Amount'] = ' | '.join(amounts_found[:3])  # Limit to 3 amounts
            
            # ENHANCED OFFICER NAME EXTRACTION
            contact_patterns = [
                r'do\s+not\s+hesitate\s+to\s+contact\s+(.+?)(?:\n|\.|,|on|at|$)',
                r'contact\s+(.+?)(?:on|at|\n|\.|,|$)',
                r'Officer\s*:?\s*(.+?)(?:\n|\.|,|$)',
                r'(?:Yours?\s+(?:faithfully|sincerely)\s*,?\s*)?([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)(?:\s*\n|\s*$)',
                r'([A-Z][A-Z\s]+[A-Z])(?:\s*\n|\s*$)'  # All caps names
            ]
            
            for pattern in contact_patterns:
                officers = re.findall(pattern, best_context, re.IGNORECASE | re.MULTILINE)
                if officers:
                    officer_name = officers[0].strip()
                    # Clean officer name - remove titles
                    officer_name = re.sub(r'^(?:Mr\.?|Mrs?\.?|Ms\.?|Dr\.?|Prof\.?)\s*', '', officer_name, flags=re.IGNORECASE)
                    officer_name = re.sub(r'[^\w\s]', '', officer_name).strip()
                    officer_name = ' '.join(officer_name.split())  # Normalize spaces
                    
                    # Validate officer name
                    if (len(officer_name) > 5 and 
                        len(officer_name.split()) >= 2 and 
                        not re.match(r'^\d+$', officer_name) and
                        'KENYA' not in officer_name.upper() and
                        'REVENUE' not in officer_name.upper()):
                        record['Officer'] = officer_name.title()
                        break
        
        # Only add record if we have essential data
        if record['PIN'] and (record['Taxpayer Name'] or record['Date'] or record['Notice']):
            records.append(record)
        else:
            print(f"WARNING: Skipping incomplete record for PIN: {pin}")
    
    print(f"SUCCESS: Extracted {len(records)} enhanced records")
    return records

if __name__ == "__main__":
    # Execute the extraction
    records = extract_enhanced_kra_data()
    
    # Save results
    if records:
        df = pd.DataFrame(records)
        
        # Create timestamped filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"ENHANCED_KRA_extraction_{timestamp}.xlsx"
        df.to_excel(output_file, index=False)
        
        print(f"SAVED: {len(records)} records to {output_file}")
        
        # Show sample data
        if len(df) > 0:
            print(f"\nSAMPLE ENHANCED RECORD:")
            sample = df.iloc[0]
            print(f"  Date: {sample['Date']}")
            print(f"  Notice: {sample['Notice']}")
            print(f"  Name: {sample['Taxpayer Name']}")
            print(f"  PIN: {sample['PIN']}")
            print(f"  Amount: {sample['Pre Amount']}")
            print(f"  Officer: {sample['Officer']}")
            
            # Quality metrics
            dates_filled = df['Date'].notna().sum()
            officers_filled = df['Officer'].notna().sum()
            amounts_filled = df['Pre Amount'].notna().sum()
            notices_filled = df['Notice'].notna().sum()
            
            print(f"\nENHANCED QUALITY METRICS:")
            print(f"  Dates filled: {dates_filled}/{len(df)} ({dates_filled/len(df)*100:.1f}%)")
            print(f"  Officers filled: {officers_filled}/{len(df)} ({officers_filled/len(df)*100:.1f}%)")
            print(f"  Amounts filled: {amounts_filled}/{len(df)} ({amounts_filled/len(df)*100:.1f}%)")
            print(f"  Notices filled: {notices_filled}/{len(df)} ({notices_filled/len(df)*100:.1f}%)")
    else:
        print("ERROR: No records extracted")
