# detailed_pdf_analysis.py
import pdfplumber
import pandas as pd
import re
import os

def detailed_pdf_analysis(pdf_path):
    """
    Performs a comprehensive analysis of the PDF file.
    """
    print(f"=== DETAILED PDF ANALYSIS ===")
    print(f"File: {pdf_path}")
    print(f"File size: {os.path.getsize(pdf_path):,} bytes")
    
    with pdfplumber.open(pdf_path) as pdf:
        print(f"Number of pages: {len(pdf.pages)}")
        
        # Check PDF metadata
        if hasattr(pdf, 'metadata') and pdf.metadata:
            print(f"\nPDF Metadata:")
            for key, value in pdf.metadata.items():
                print(f"  {key}: {value}")
        
        # Analyze first few pages in detail
        for page_num in range(min(3, len(pdf.pages))):
            page = pdf.pages[page_num]
            print(f"\n=== PAGE {page_num + 1} DETAILED ANALYSIS ===")
            
            # Page dimensions
            print(f"Page size: {page.width} x {page.height}")
            
            # Try different text extraction methods
            print("\n1. Standard text extraction:")
            text = page.extract_text()
            if text and text.strip():
                print(f"   Found {len(text)} characters")
                print(f"   First 200 chars: {repr(text[:200])}")
            else:
                print("   No text found with standard extraction")
            
            # Try text extraction with layout preservation
            print("\n2. Layout-preserving extraction:")
            try:
                text_layout = page.extract_text(layout=True)
                if text_layout and text_layout.strip() and text_layout != text:
                    print(f"   Found {len(text_layout)} characters with layout")
                    print(f"   First 200 chars: {repr(text_layout[:200])}")
                else:
                    print("   No additional text with layout preservation")
            except:
                print("   Layout extraction failed")
            
            # Check for images
            print("\n3. Image analysis:")
            try:
                images = page.images
                if images:
                    print(f"   Found {len(images)} image(s)")
                    for i, img in enumerate(images):
                        print(f"   Image {i+1}: {img.get('width', 'unknown')}x{img.get('height', 'unknown')}")
                else:
                    print("   No images found")
            except:
                print("   Could not analyze images")
            
            # Check page objects
            print("\n4. Page objects:")
            try:
                objects = page.objects
                total_objects = sum(len(objects.get(obj_type, [])) for obj_type in objects.keys())
                print(f"   Total objects: {total_objects}")
                for obj_type, obj_list in objects.items():
                    if obj_list:
                        print(f"   {obj_type}: {len(obj_list)}")
            except:
                print("   Could not analyze page objects")
            
            # Try to extract tables
            print("\n5. Table extraction:")
            try:
                tables = page.extract_tables()
                if tables:
                    print(f"   Found {len(tables)} table(s)")
                    for i, table in enumerate(tables):
                        if table:
                            print(f"   Table {i+1}: {len(table)} rows x {len(table[0]) if table else 0} columns")
                            # Show first few cells
                            if table and table[0]:
                                print(f"   First row: {table[0][:3]}...")
                else:
                    print("   No tables found")
            except:
                print("   Table extraction failed")
            
            # Character-level analysis
            print("\n6. Character-level analysis:")
            try:
                chars = page.chars
                if chars:
                    print(f"   Found {len(chars)} character objects")
                    # Sample a few characters
                    sample_chars = chars[:10]
                    char_texts = [char.get('text', '') for char in sample_chars]
                    print(f"   Sample characters: {char_texts}")
                    
                    # Check character positions
                    if len(chars) > 0:
                        first_char = chars[0]
                        print(f"   First character position: x={first_char.get('x0', 'unknown')}, y={first_char.get('y0', 'unknown')}")
                else:
                    print("   No character objects found")
            except:
                print("   Character analysis failed")
            
            print("-" * 60)

def check_pdf_type(pdf_path):
    """
    Determines the type of PDF (text-based, image-based, or mixed).
    """
    print(f"\n=== PDF TYPE DETECTION ===")
    
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        text_pages = 0
        image_pages = 0
        char_pages = 0
        
        for page in pdf.pages:
            # Check for extractable text
            text = page.extract_text()
            if text and text.strip():
                text_pages += 1
            
            # Check for character objects
            try:
                chars = page.chars
                if chars:
                    char_pages += 1
            except:
                pass
            
            # Check for images
            try:
                images = page.images
                if images:
                    image_pages += 1
            except:
                pass
        
        print(f"Pages with extractable text: {text_pages}/{total_pages}")
        print(f"Pages with character objects: {char_pages}/{total_pages}")
        print(f"Pages with images: {image_pages}/{total_pages}")
        
        if text_pages > 0:
            print("✓ PDF contains some extractable text")
        elif char_pages > 0:
            print("⚠ PDF has character objects but no extractable text (might need different extraction method)")
        elif image_pages > 0:
            print("⚠ PDF appears to be image-based (requires OCR)")
        else:
            print("✗ PDF structure unclear - might be corrupted or protected")

def extract_sample_content(pdf_path, max_pages=5):
    """
    Extracts and displays sample content from the PDF.
    """
    print(f"\n=== SAMPLE CONTENT EXTRACTION ===")
    
    with pdfplumber.open(pdf_path) as pdf:
        total_extracted = 0
        
        for i, page in enumerate(pdf.pages[:max_pages], 1):
            print(f"\n--- Sample from Page {i} ---")
            
            # Try multiple extraction methods
            methods = [
                ("Standard", lambda p: p.extract_text()),
                ("Layout", lambda p: p.extract_text(layout=True)),
                ("Characters", lambda p: ''.join([c.get('text', '') for c in p.chars[:100]])),
            ]
            
            for method_name, method_func in methods:
                try:
                    content = method_func(page)
                    if content and content.strip():
                        print(f"{method_name} extraction:")
                        print(f"  Length: {len(content)} characters")
                        print(f"  Sample: {repr(content[:150])}")
                        total_extracted += len(content)
                        break  # Use first successful method
                except Exception as e:
                    print(f"{method_name} extraction failed: {e}")
            else:
                print("No content extracted with any method")
        
        print(f"\nTotal characters extracted: {total_extracted}")

def main():
    pdf_filename = "input.pdf"
    pdf_path = os.path.join(os.path.dirname(__file__), pdf_filename)
    
    if not os.path.exists(pdf_path):
        print(f"PDF file not found: {pdf_path}")
        return
    
    try:
        detailed_pdf_analysis(pdf_path)
        check_pdf_type(pdf_path)
        extract_sample_content(pdf_path)
    except Exception as e:
        print(f"Analysis failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
