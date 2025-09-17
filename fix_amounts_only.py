import pandas as pd
import re
import pdfplumber
import pytesseract
import os
import shutil
from datetime import datetime

# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def analyze_current_amounts():
    """Analyze current Pre Amount data quality"""
    print("=== ANALYZING CURRENT PRE AMOUNTS ===")
    
    # Load the current data
    df = pd.read_excel('FINAL_CAPITALIZED_DATES_PERFECT_KRA_EXTRACTION_20250917_122316.xlsx')
    print(f"Loaded {len(df)} records")
    
    # Analyze Pre Amount field
    pre_amounts = df['Pre Amount'].dropna()
    print(f"\nPre Amount analysis:")
    print(f"  Filled: {len(pre_amounts)}/{len(df)} ({len(pre_amounts)/len(df)*100:.1f}%)")
    print(f"  Empty: {df['Pre Amount'].isna().sum()}")
    
    print(f"\nSample Pre Amounts:")
    for i, amount in enumerate(pre_amounts.head(10)):
        print(f"  {i+1}. {amount}")
    
    # Check for patterns in amounts
    print(f"\nAmount patterns analysis:")
    patterns = {
        'With commas': 0,
        'With decimals': 0,
        'Multiple amounts': 0,
        'Simple numbers': 0,
        'With currency': 0
    }
    
    for amount in pre_amounts:
        amount_str = str(amount)
        if ',' in amount_str:
            patterns['With commas'] += 1
        if '.' in amount_str:
            patterns['With decimals'] += 1
        if '|' in amount_str or 'and' in amount_str.lower():
            patterns['Multiple amounts'] += 1
        if re.match(r'^\d+$', amount_str.replace(',', '').replace('.', '')):
            patterns['Simple numbers'] += 1
        if any(curr in amount_str.upper() for curr in ['KSH', 'KSHS', 'USD', '$']):
            patterns['With currency'] += 1
    
    for pattern, count in patterns.items():
        print(f"  {pattern}: {count}")
    
    return df

def extract_amount_focused(text):
    """Enhanced amount extraction focusing on tax computation tables"""
    if not text:
        return ""
    
    # Look for tax computation tables and key amount patterns
    amounts_found = []
    
    # Pattern 1: Look for "Tax at Rates" amounts (most reliable)
    tax_rate_patterns = [
        r'Tax at Rates[^\d]*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        r'Tax at\s+\d+%[^\d]*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        r'Tax\s+@\s*\d+%[^\d]*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)'
    ]
    
    for pattern in tax_rate_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            if len(match.replace(',', '').replace('.', '')) > 3:  # Significant amount
                amounts_found.append(f"TAX: {match}")
    
    # Pattern 2: Look for penalty amounts
    penalty_patterns = [
        r'Penalty[^\d]*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        r'Penalty\s+@\s*\d+%[^\d]*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)'
    ]
    
    for pattern in penalty_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            if len(match.replace(',', '').replace('.', '')) > 2:
                amounts_found.append(f"PENALTY: {match}")
    
    # Pattern 3: Look for total amounts
    total_patterns = [
        r'Total[^\d]*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        r'Amount Due[^\d]*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        r'Balance[^\d]*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)'
    ]
    
    for pattern in total_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            if len(match.replace(',', '').replace('.', '')) > 3:
                amounts_found.append(f"TOTAL: {match}")
    
    # Pattern 4: Look for table structure amounts
    lines = text.split('\n')
    for i, line in enumerate(lines):
        # Look for lines that might be in tax computation table
        if any(keyword in line.upper() for keyword in ['TAX', 'AMOUNT', 'YEAR', 'COMPUTATION']):
            # Check next few lines for amounts
            for j in range(i, min(i+10, len(lines))):
                if j < len(lines):
                    amounts_in_line = re.findall(r'\b(\d{1,3}(?:,\d{3})+(?:\.\d{2})?)\b', lines[j])
                    for amount in amounts_in_line:
                        if len(amount.replace(',', '').replace('.', '')) > 4:  # Significant amounts only
                            amounts_found.append(f"TABLE: {amount}")
    
    # Pattern 5: General significant amounts (fallback)
    if not amounts_found:
        general_amounts = re.findall(r'\b(\d{1,3}(?:,\d{3})+(?:\.\d{2})?)\b', text)
        for amount in general_amounts:
            if len(amount.replace(',', '').replace('.', '')) > 4:  # Only large amounts
                amounts_found.append(amount)
    
    # Return the most relevant amount
    if amounts_found:
        # Prioritize TAX amounts, then TOTAL, then PENALTY, then TABLE, then general
        for prefix in ['TAX:', 'TOTAL:', 'PENALTY:', 'TABLE:']:
            for amount in amounts_found:
                if amount.startswith(prefix):
                    return amount.replace(prefix, '').strip()
        
        # If no prefixed amounts, return the largest general amount
        general_amounts = [amt for amt in amounts_found if not ':' in amt]
        if general_amounts:
            # Sort by numeric value to get the largest
            try:
                largest = max(general_amounts, key=lambda x: float(x.replace(',', '')))
                return largest
            except:
                return general_amounts[0]
        
        return amounts_found[0].replace('TAX:', '').replace('TOTAL:', '').replace('PENALTY:', '').replace('TABLE:', '').strip()
    
    return ""

def fix_amounts_only():
    """Focus specifically on improving Pre Amount extraction"""
    print("=== FIXING PRE AMOUNTS ONLY ===")
    
    # Load current data
    df = pd.read_excel('FINAL_CAPITALIZED_DATES_PERFECT_KRA_EXTRACTION_20250917_122316.xlsx')
    print(f"Loaded {len(df)} records")
    
    # Process each PDF to re-extract amounts with better logic
    pdf_files = [f'input{i}.pdf' for i in range(1, 8)]
    all_amounts = []
    
    record_index = 0
    
    for pdf_file in pdf_files:
        if not os.path.exists(pdf_file):
            print(f"Warning: {pdf_file} not found, skipping...")
            continue
        
        print(f"\nRe-extracting amounts from {pdf_file}...")
        
        # Clear OCR cache
        if os.path.exists('input.pdf'):
            os.remove('input.pdf')
        shutil.copy2(pdf_file, 'input.pdf')
        
        with pdfplumber.open('input.pdf') as pdf:
            for page_num in range(len(pdf.pages)):
                page = pdf.pages[page_num]
                
                # Convert to image and OCR
                img = page.within_bbox((0, 0, page.width, page.height)).to_image(resolution=300)
                pil_img = img.original
                
                # OCR the page
                ocr_text = pytesseract.image_to_string(pil_img, config='--psm 6')
                
                # Skip pages without meaningful content
                if len(ocr_text.strip()) < 100:
                    continue
                
                # Extract improved amount
                improved_amount = extract_amount_focused(ocr_text)
                all_amounts.append(improved_amount)
                
                if record_index < len(df):
                    old_amount = df.at[record_index, 'Pre Amount'] if pd.notna(df.at[record_index, 'Pre Amount']) else ""
                    if improved_amount != str(old_amount):
                        print(f"  Page {page_num + 1}: '{old_amount}' -> '{improved_amount}'")
                
                record_index += 1
    
    # Update the DataFrame with improved amounts
    print(f"\nUpdating {min(len(all_amounts), len(df))} records with improved amounts...")
    
    updates_made = 0
    for i in range(min(len(all_amounts), len(df))):
        if all_amounts[i] and all_amounts[i] != str(df.at[i, 'Pre Amount']):
            df.at[i, 'Pre Amount'] = all_amounts[i]
            updates_made += 1
    
    print(f"Amount updates made: {updates_made}")
    
    # Save updated data
    amounts_fixed_filename = f"AMOUNTS_FIXED_CAPITALIZED_KRA_EXTRACTION_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(amounts_fixed_filename, index=False)
    
    print(f"\n=== AMOUNT FIXING COMPLETE ===")
    print(f"Saved to: {amounts_fixed_filename}")
    
    # Analyze improved results
    new_amounts = df['Pre Amount'].dropna()
    print(f"\nImproved amount statistics:")
    print(f"  Filled: {len(new_amounts)}/{len(df)} ({len(new_amounts)/len(df)*100:.1f}%)")
    print(f"  Empty: {df['Pre Amount'].isna().sum()}")
    
    print(f"\nSample improved amounts:")
    for i, amount in enumerate(new_amounts.head(10)):
        print(f"  {i+1}. {amount}")
    
    return amounts_fixed_filename

if __name__ == "__main__":
    # First analyze current amounts
    current_df = analyze_current_amounts()
    
    # Then fix amounts
    result_file = fix_amounts_only()
    print(f"\n✅ AMOUNT FIXING COMPLETE: {result_file}")
