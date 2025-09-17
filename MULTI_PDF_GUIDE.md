# Multi-PDF KRA Tax Notice Processor

## Overview
This script can process multiple PDF files containing KRA Tax Notices and extract all data into a single Excel file.

## Features
✅ Process multiple PDF files at once
✅ OCR text extraction from image-based PDFs
✅ Extract all required fields (Date, Notice, Taxpayer Name, PIN, etc.)
✅ Handle multiple tax years with year labeling
✅ Combine all data into one Excel file
✅ Track which PDF each record came from

## How to Use

### Step 1: Prepare Your PDF Files
1. Place all your PDF files in the same directory as `multi_pdf_processor.py`
2. You can have any number of PDF files (e.g., `tax_notices_2024.pdf`, `notices_batch1.pdf`, etc.)

### Step 2: Run the Script
```bash
python multi_pdf_processor.py
```

### Step 3: Select PDFs to Process
The script will show you all PDF files found and ask:
- **Process all PDFs?** Type `y` to process all files
- **Select specific PDFs?** Type numbers like `1,3,5` to process only certain files

### Step 4: Wait for Processing
The script will:
1. Extract text from each PDF using OCR
2. Parse all tax notice data
3. Combine everything into one Excel file

## Output
- **Excel File:** `combined_kra_tax_notices_YYYYMMDD_HHMMSS.xlsx`
- **Columns:**
  - PDF Source (which PDF the data came from)
  - Date (with proper formatting: 15th September, 2025)
  - Notice (PRE-ASSESSMENT or NOTICE UNDER SECTION)
  - Taxpayer Name
  - PIN
  - Pre Amount (with years: e.g., "391,513.46 (2020) | 13,537.61 (2024)")
  - Final Amount (empty as requested)
  - Officer (Brian Kipruto, Sharon Cheruiyot, etc.)
  - Source Pages (which pages in the PDF)

## Example Output
```
PDF Source          | Taxpayer Name                    | Pre Amount                    | Officer
tax_notices_2024.pdf| BEATRICE JEROTICH KIPSANG       | 391,513.46 (2020) | 13,537.61 (2024) | Brian Kipruto
notices_batch1.pdf  | JUDYJAY COM LTD                 | 64,025.66 (2025) | 750,288.00 (2024) | Brian Kipruto
```

## Processing Summary
After completion, you'll see:
- Total records extracted
- Number of PDFs processed
- Records by PDF file
- Records by officer
- Records with tax amounts

## Requirements
- Python packages: pandas, pdfplumber, pytesseract, Pillow, openpyxl
- Tesseract OCR installed on system

## Directory Structure Created
```
your_folder/
├── multi_pdf_processor.py
├── your_pdf_files.pdf
├── extracted_texts/          # OCR extracted text files
├── combined_kra_tax_notices_*.xlsx  # Final output
```

## Benefits
1. **Batch Processing:** Handle dozens of PDF files at once
2. **Data Consolidation:** All records in one Excel file for easy analysis
3. **Source Tracking:** Know which PDF each record came from
4. **Year Tracking:** Multi-year tax amounts properly labeled
5. **Complete Automation:** No manual data entry required
