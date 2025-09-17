import pandas as pd
import re
from datetime import datetime

def fix_dates_only():
    """Fix only the date formatting issues in the capitalized extraction"""
    print("=== FIXING DATES ONLY ===")
    
    # Load the capitalized data
    df = pd.read_excel('CAPITALIZED_KRA_EXTRACTION_20250917_121040.xlsx')
    print(f"Loaded {len(df)} records")
    
    # Function to fix date formatting
    def fix_date_format(date_str):
        if pd.isna(date_str) or not date_str:
            return ""
        
        date_str = str(date_str).strip()
        
        # Fix common OCR errors in dates
        # "20TH25TH" should be "2025"
        date_str = re.sub(r'20TH25TH', '2025', date_str, flags=re.IGNORECASE)
        date_str = re.sub(r'20TH25', '2025', date_str, flags=re.IGNORECASE)
        date_str = re.sub(r'20\d{2}TH', '2025', date_str, flags=re.IGNORECASE)
        
        # Fix other year variations
        date_str = re.sub(r'20[A-Z]{2}', '2025', date_str, flags=re.IGNORECASE)
        date_str = re.sub(r'2[0O][2-9][0-9A-Z]', '2025', date_str, flags=re.IGNORECASE)
        
        # Clean up extra commas and spaces
        date_str = re.sub(r',+', ',', date_str)  # Multiple commas to single
        date_str = re.sub(r'\s+', ' ', date_str)  # Multiple spaces to single
        date_str = re.sub(r',\s*,', ',', date_str)  # Remove double commas
        
        # Fix common month/day patterns
        # "26TH," -> "26TH "
        date_str = re.sub(r'(\d{1,2}(?:ST|ND|RD|TH)),(\s*[A-Z])', r'\1 \2', date_str)
        
        # Ensure proper format: "26TH AUGUST, 2025"
        # Pattern: number + ordinal + month + year
        date_patterns = [
            # "26TH AUGUST, 2025" format
            r'(\d{1,2}(?:ST|ND|RD|TH))\s*([A-Z]+),?\s*(2025)',
            # "26 AUGUST, 2025" format (missing ordinal)
            r'(\d{1,2})\s*([A-Z]+),?\s*(2025)',
            # Fix cases where ordinal is attached: "26THAUGUST"
            r'(\d{1,2}(?:ST|ND|RD|TH))([A-Z]+),?\s*(2025)'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, date_str)
            if match:
                day = match.group(1)
                month = match.group(2)
                year = match.group(3)
                
                # Add ordinal if missing
                if not re.search(r'(?:ST|ND|RD|TH)$', day):
                    day_num = int(re.search(r'\d+', day).group())
                    if 10 <= day_num % 100 <= 20:
                        ordinal = 'TH'
                    else:
                        ordinal = {1: 'ST', 2: 'ND', 3: 'RD'}.get(day_num % 10, 'TH')
                    day = str(day_num) + ordinal
                
                # Format as "DAY MONTH, YEAR"
                fixed_date = f"{day} {month}, {year}"
                return fixed_date.upper()
        
        # If no pattern matched, return cleaned version
        return date_str.upper()
    
    # Apply date fixes
    print("\nFixing dates...")
    dates_fixed = 0
    
    for idx, row in df.iterrows():
        original_date = row['Date']
        if pd.notna(original_date) and original_date != '':
            fixed_date = fix_date_format(original_date)
            
            if fixed_date != original_date:
                df.at[idx, 'Date'] = fixed_date
                dates_fixed += 1
                print(f"  Row {idx}: '{original_date}' -> '{fixed_date}'")
    
    print(f"\nTotal dates fixed: {dates_fixed}")
    
    # Save the fixed data
    fixed_filename = f"CAPITALIZED_DATES_FIXED_KRA_EXTRACTION_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(fixed_filename, index=False)
    
    print(f"\n=== DATE FIXING COMPLETE ===")
    print(f"Saved to: {fixed_filename}")
    
    # Show sample of fixed dates
    print(f"\nSample fixed dates:")
    date_samples = df['Date'].dropna().head(10)
    for i, date in enumerate(date_samples):
        print(f"  {i+1}. {date}")
    
    return fixed_filename

if __name__ == "__main__":
    result_file = fix_dates_only()
    print(f"\n✅ DATES FIXED: {result_file}")
