# simple_ocr_extractor.py
import os
import sys

def check_and_install_ocr():
    """
    Simple OCR setup for Windows
    """
    print("=== Simple OCR Setup ===")
    
    # Check if we can use Windows built-in OCR (Windows 10/11)
    try:
        # Try to use Windows OCR through PowerShell
        import subprocess
        result = subprocess.run([
            "powershell", "-Command", 
            "Get-WindowsCapability -Online | Where-Object Name -like '*OCR*'"
        ], capture_output=True, text=True, timeout=10)
        
        if "OCR" in result.stdout:
            print("✓ Windows OCR capability detected")
            return True
    except:
        pass
    
    # Alternative: Try online OCR service approach
    print("Setting up alternative OCR method...")
    return False

def extract_pdf_pages_as_images():
    """
    Extract PDF pages as images for manual processing
    """
    try:
        from pdf2image import convert_from_path
        import os
        
        pdf_path = os.path.join(os.path.dirname(__file__), "input.pdf")
        output_dir = os.path.join(os.path.dirname(__file__), "pdf_images")
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        print(f"Converting PDF pages to images...")
        print(f"Output directory: {output_dir}")
        
        # Convert first 3 pages as a test
        images = convert_from_path(pdf_path, first_page=1, last_page=3)
        
        for i, image in enumerate(images, 1):
            image_path = os.path.join(output_dir, f"page_{i:02d}.png")
            image.save(image_path, "PNG")
            print(f"Saved: page_{i:02d}.png")
        
        print(f"\n✓ Successfully converted {len(images)} pages to images")
        print("You can now:")
        print("1. Use online OCR tools (like Google Drive OCR, Adobe Acrobat Online)")
        print("2. Upload these images to extract text")
        print("3. Copy the extracted text back for processing")
        
        return True
        
    except Exception as e:
        print(f"Image conversion failed: {e}")
        return False

def create_step_by_step_guide():
    """
    Creates a step-by-step guide for manual processing
    """
    guide = """
# Step-by-Step Data Extraction Guide

## Your PDF Analysis:
- File: input.pdf (10.3 MB, 28 pages)
- Type: Scanned document (image-based)
- Each page contains 1 full-page image

## Extraction Options:

### Option A: Online OCR (Easiest)
1. Go to Google Drive (drive.google.com)
2. Upload your input.pdf file
3. Right-click -> "Open with" -> "Google Docs"
4. Google will automatically OCR the PDF
5. Copy the text from Google Docs
6. Use our parsing script to structure the data

### Option B: Adobe Acrobat Online
1. Go to acrobat.adobe.com
2. Use "PDF to Word" or "PDF to Excel" converter
3. Upload your input.pdf
4. Download the converted file
5. Extract the data manually

### Option C: Windows 10/11 Built-in OCR
1. Open input.pdf in Edge browser
2. Select text (if OCR is enabled)
3. Copy and paste into our template

### Option D: Manual Entry (Most Accurate)
1. Open the Excel template we created: data_entry_template.xlsx
2. View your PDF side-by-side
3. Enter data manually (28 pages, estimated 1-2 hours)

## Data Fields to Extract:
- Date
- Notice
- Taxpayer Name  
- PIN
- Pre Amount
- Final Amount
- Officer

## After Extraction:
Run our processing script to clean and format the data.
"""
    
    guide_path = os.path.join(os.path.dirname(__file__), "extraction_guide.txt")
    with open(guide_path, "w", encoding="utf-8") as f:
        f.write(guide)
    
    print(f"✓ Created extraction guide: {guide_path}")
    return guide_path

def main():
    print("=== PDF Data Extraction Helper ===")
    print("Your PDF is image-based and requires OCR or manual processing.")
    print()
    
    # Try to convert some pages to images
    if extract_pdf_pages_as_images():
        print("\n" + "="*50)
    
    # Create guide
    create_step_by_step_guide()
    
    print("\n" + "="*50)
    print("NEXT STEPS:")
    print("1. Check the 'pdf_images' folder for sample page images")
    print("2. Read 'extraction_guide.txt' for detailed instructions")
    print("3. Choose your preferred extraction method")
    print("4. Use our Excel template for final data organization")

if __name__ == "__main__":
    main()
