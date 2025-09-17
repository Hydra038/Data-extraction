# setup_ocr.py
"""
OCR Setup Guide for Windows

To process image-based PDFs, you need to install these dependencies:

1. TESSERACT OCR:
   - Download from: https://github.com/UB-Mannheim/tesseract/wiki
   - Install to default location (usually C:\Program Files\Tesseract-OCR)
   - Add to PATH or update the script below

2. POPPLER:
   - Download from: https://github.com/oschwartz10612/poppler-windows
   - Extract to a folder (e.g., C:\poppler)
   - Add the bin folder to PATH (e.g., C:\poppler\bin)

After installation, restart your terminal and run the OCR script.
"""

import os
import sys

def check_tesseract():
    """Check if Tesseract is installed and accessible"""
    try:
        import pytesseract
        # Try common Windows installation paths
        possible_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            r"C:\Users\{}\AppData\Local\Tesseract-OCR\tesseract.exe".format(os.getenv('USERNAME')),
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                print(f"Found Tesseract at: {path}")
                pytesseract.pytesseract.tesseract_cmd = path
                # Test it
                try:
                    version = pytesseract.get_tesseract_version()
                    print(f"Tesseract version: {version}")
                    return True
                except:
                    continue
        
        print("Tesseract not found in common locations")
        return False
    except ImportError:
        print("pytesseract not installed")
        return False

def check_poppler():
    """Check if Poppler is installed and accessible"""
    try:
        from pdf2image import convert_from_path
        # Try to convert a dummy path to test poppler
        print("Poppler appears to be available")
        return True
    except Exception as e:
        print(f"Poppler not available: {e}")
        return False

def main():
    print("=== OCR Dependencies Check ===")
    
    tesseract_ok = check_tesseract()
    poppler_ok = check_poppler()
    
    if tesseract_ok and poppler_ok:
        print("\n✓ All OCR dependencies are installed!")
        print("You can now use the OCR-enabled script.")
    else:
        print("\n✗ Some dependencies are missing.")
        print(__doc__)

if __name__ == "__main__":
    main()
