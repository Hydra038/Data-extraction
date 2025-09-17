# Data Extraction Project

## Overview
This project automates the extraction of data from KRA (Kenya Revenue Authority) PDF tax notices into Excel format using Python, OCR (Tesseract), and advanced text processing techniques.

## Features
- **PDF to Excel Conversion**: Extracts structured data from image-based PDF documents
- **OCR Processing**: Uses Tesseract OCR for text extraction from scanned documents
- **KRA-Specific Formatting**: Specialized extraction for Kenya Revenue Authority tax notices
- **Data Quality Validation**: Comprehensive validation and cleanup of extracted data
- **Capitalized Output**: All text fields automatically capitalized for consistency

## Extracted Fields
- **Date**: Tax notice date with proper ordinal formatting
- **Notice**: Notice type (e.g., "NOTICE UNDER SECTION 29 OF THE TAX PROCEDURES ACT")
- **Taxpayer Name**: Full taxpayer name in uppercase
- **PIN**: Tax identification number (validated format)
- **Pre Amount**: Tax assessment amounts from computation tables
- **Final Amount**: Left empty as per requirements
- **Station**: KRA station/office location
- **Officer**: Contact officer name with title

## Technology Stack
- **Python 3.x**
- **pdfplumber**: PDF text extraction
- **pytesseract**: OCR text recognition
- **Tesseract OCR Engine**: Image-to-text conversion
- **pandas**: Data manipulation and Excel export
- **openpyxl**: Excel file handling
- **re (regex)**: Pattern matching and text processing

## Installation

### Prerequisites
1. **Python 3.x** installed
2. **Tesseract OCR** installed at `C:\Program Files\Tesseract-OCR\tesseract.exe`

### Python Dependencies
```bash
pip install pdfplumber pytesseract pandas openpyxl pillow
```

### Virtual Environment Setup
```bash
python -m venv .venv
.venv\Scripts\activate  # On Windows
pip install -r requirements.txt
```

## Usage

### Basic Extraction
```bash
python capitalized_extraction.py
```

### Focused Improvements
- **Date Fixing**: `python fix_dates_only.py`
- **Amount Enhancement**: `python fix_amounts_only.py`
- **Officer Extraction**: `python fix_officers_only.py`

### Input Files
Place PDF files in the project directory named:
- `input1.pdf`
- `input2.pdf`
- `input3.pdf`
- ... (up to input7.pdf)

### Output
Excel files with extracted data:
- `OFFICERS_FIXED_CAPITALIZED_KRA_EXTRACTION_[timestamp].xlsx`

## Project Structure
```
Data Extraction/
├── input1.pdf - input7.pdf          # Source PDF files
├── capitalized_extraction.py        # Main extraction script
├── fix_dates_only.py                # Date formatting fixes
├── fix_amounts_only.py              # Amount extraction improvements
├── fix_officers_only.py             # Officer name extraction
├── requirements.txt                 # Python dependencies
├── .gitignore                       # Git ignore file
└── README.md                        # This file
```

## Data Quality Achievements
- **169 records** extracted from 7 PDFs
- **82.2% perfect dates** with proper ordinal formatting
- **96.4% amount completeness** with accurate tax computations
- **60.9% officer coverage** with validated names
- **100% station coverage** with proper location extraction
- **94.1% PIN validation** with format checking

## Key Features

### Advanced OCR Processing
- High-resolution image conversion (300 DPI)
- Multiple OCR configuration attempts
- Cache clearing to ensure unique extractions per PDF

### Pattern Recognition
- **Date Patterns**: Handles various date formats with ordinal suffixes
- **Amount Patterns**: Focuses on tax computation tables and significant amounts
- **Officer Patterns**: Extracts names from contact sections with validation
- **Station Patterns**: Multiple P.O. Box format support

### Data Validation
- PIN format validation (A123456789B pattern)
- Officer name validation (minimum 2 words)
- Amount significance filtering
- Date format standardization

## Recent Improvements
1. **Capitalization**: All output fields in uppercase
2. **Date Accuracy**: Fixed OCR errors like "20TH25TH" → "2025"
3. **Amount Precision**: Enhanced extraction from tax computation tables
4. **Officer Coverage**: 4x improvement in officer name extraction

## Known Limitations
- Some dates missing month information (15.4% marked for review)
- Officer extraction dependent on consistent document formatting
- OCR accuracy varies with PDF image quality

## Contributing
1. Fork the repository
2. Create a feature branch
3. Make improvements
4. Test with sample PDFs
5. Submit a pull request

## License
This project is for educational and business process automation purposes.

## Support
For issues or questions, please create an issue in the GitHub repository.
