import pandas as pd
import re
import pdfplumber
import pytesseract
import os
import shutil
from datetime import datetime

# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_officer_focused(text):
    """Enhanced officer name extraction using established patterns"""
    if not text:
        return ""
    
    # Primary patterns for officer extraction (based on previous successful extractions)
    officer_patterns = [
        # Pattern 1: "hesitate to contact [OFFICER NAME] on phone"
        r'hesitate to contact\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+on\s+phone',
        
        # Pattern 2: "contact [OFFICER NAME] on phone number"
        r'contact\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+on\s+phone\s+number',
        
        # Pattern 3: "contact [MR/MS OFFICER NAME]"
        r'contact\s+(Mr\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        r'contact\s+(Ms\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        
        # Pattern 4: Direct officer line patterns
        r'Officer[:\s]*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        
        # Pattern 5: "Mr/Ms [NAME]" patterns (standalone)
        r'\bMr\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        r'\bMs\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        
        # Pattern 6: Names before phone numbers
        r'([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+on\s+phone',
        r'([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+on\s+\d',
        
        # Pattern 7: Names in signature areas
        r'Yours\s+faithfully[,\s]*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        r'Regards[,\s]*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)'
    ]
    
    # Search through patterns in order of reliability
    for pattern in officer_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            officer = match.strip()
            
            # Validate officer name
            if is_valid_officer_name(officer):
                return officer.upper()  # Return in uppercase as requested
    
    # Alternative approach: Look for names in contact sections
    lines = text.split('\n')
    for i, line in enumerate(lines):
        # Look for contact-related lines
        if any(keyword in line.lower() for keyword in ['contact', 'phone', 'hesitate', 'officer']):
            # Extract potential names from this line and nearby lines
            for j in range(max(0, i-2), min(len(lines), i+3)):
                potential_names = extract_names_from_line(lines[j])
                for name in potential_names:
                    if is_valid_officer_name(name):
                        return name.upper()
    
    return ""

def is_valid_officer_name(name):
    """Validate if extracted text is a valid officer name"""
    if not name or len(name.strip()) < 3:
        return False
    
    name = name.strip()
    
    # Remove titles
    name_without_title = re.sub(r'^(Mr\.?|Ms\.?|Mrs\.?)\s+', '', name, flags=re.IGNORECASE)
    
    # Should have at least 2 words (first name + last name)
    words = name_without_title.split()
    if len(words) < 2:
        return False
    
    # Each word should start with capital letter and be alphabetic
    for word in words:
        if not word[0].isupper() or not word.isalpha():
            return False
    
    # Exclude common non-name patterns
    exclude_patterns = [
        r'Kenya Revenue',
        r'Authority',
        r'Department',
        r'Office',
        r'Number',
        r'Phone',
        r'Email',
        r'Address',
        r'Dear Sir',
        r'Dear Madam',
        r'Tax Procedures',
        r'Income Tax'
    ]
    
    for exclude in exclude_patterns:
        if re.search(exclude, name, re.IGNORECASE):
            return False
    
    return True

def extract_names_from_line(line):
    """Extract potential names from a text line"""
    # Look for capitalized word sequences
    name_patterns = [
        r'\b([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b',
        r'\bMr\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        r'\bMs\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)'
    ]
    
    names = []
    for pattern in name_patterns:
        matches = re.findall(pattern, line)
        names.extend(matches)
    
    return names

def analyze_current_officers():
    """Analyze current officer data quality"""
    print("=== ANALYZING CURRENT OFFICER DATA ===")
    
    # Load current data
    df = pd.read_excel('AMOUNTS_FIXED_CAPITALIZED_KRA_EXTRACTION_20250917_124353.xlsx')
    print(f"Loaded {len(df)} records")
    
    # Analyze Officer field
    officers = df['Officer'].dropna()
    print(f"\nOfficer analysis:")
    print(f"  Filled: {len(officers)}/{len(df)} ({len(officers)/len(df)*100:.1f}%)")
    print(f"  Empty: {df['Officer'].isna().sum()}")
    
    print(f"\nSample current officers:")
    for i, officer in enumerate(officers.head(10)):
        print(f"  {i+1}. {officer}")
    
    return df

def fix_officers_only():
    """Focus specifically on improving Officer extraction"""
    print("\n=== FIXING OFFICER EXTRACTION ===")
    
    # Load current data
    df = pd.read_excel('AMOUNTS_FIXED_CAPITALIZED_KRA_EXTRACTION_20250917_124353.xlsx')
    print(f"Loaded {len(df)} records")
    
    # Process each PDF to re-extract officers with better logic
    pdf_files = [f'input{i}.pdf' for i in range(1, 8)]
    all_officers = []
    
    record_index = 0
    
    for pdf_file in pdf_files:
        if not os.path.exists(pdf_file):
            print(f"Warning: {pdf_file} not found, skipping...")
            continue
        
        print(f"\nRe-extracting officers from {pdf_file}...")
        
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
                
                # Extract improved officer
                improved_officer = extract_officer_focused(ocr_text)
                all_officers.append(improved_officer)
                
                if record_index < len(df):
                    old_officer = df.at[record_index, 'Officer'] if pd.notna(df.at[record_index, 'Officer']) else ""
                    if improved_officer and improved_officer != str(old_officer):
                        print(f"  Page {page_num + 1}: '{old_officer}' -> '{improved_officer}'")
                
                record_index += 1
    
    # Update the DataFrame with improved officers
    print(f"\nUpdating {min(len(all_officers), len(df))} records with improved officers...")
    
    updates_made = 0
    for i in range(min(len(all_officers), len(df))):
        if all_officers[i] and all_officers[i] != str(df.at[i, 'Officer']):
            df.at[i, 'Officer'] = all_officers[i]
            updates_made += 1
    
    print(f"Officer updates made: {updates_made}")
    
    # Save updated data
    officers_fixed_filename = f"OFFICERS_FIXED_CAPITALIZED_KRA_EXTRACTION_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(officers_fixed_filename, index=False)
    
    print(f"\n=== OFFICER FIXING COMPLETE ===")
    print(f"Saved to: {officers_fixed_filename}")
    
    # Analyze improved results
    new_officers = df['Officer'].dropna()
    print(f"\nImproved officer statistics:")
    print(f"  Filled: {len(new_officers)}/{len(df)} ({len(new_officers)/len(df)*100:.1f}%)")
    print(f"  Empty: {df['Officer'].isna().sum()}")
    
    print(f"\nSample improved officers:")
    for i, officer in enumerate(new_officers.head(10)):
        print(f"  {i+1}. {officer}")
    
    return officers_fixed_filename

if __name__ == "__main__":
    # First analyze current officers
    current_df = analyze_current_officers()
    
    # Then fix officers
    result_file = fix_officers_only()
    print(f"\n✅ OFFICER FIXING COMPLETE: {result_file}")
