# pdf_analyzer.py
import pdfplumber
import pandas as pd
import re
import os

def analyze_pdf_structure(pdf_path):
    """
    Analyzes the PDF structure to understand how data is organized.
    """
    print(f"Analyzing PDF structure: {pdf_path}")
    
    with pdfplumber.open(pdf_path) as pdf:
        print(f"PDF has {len(pdf.pages)} pages")
        
        for i, page in enumerate(pdf.pages[:3], 1):  # Analyze first 3 pages
            print(f"\n=== PAGE {i} ANALYSIS ===")
            
            # Check for text
            text = page.extract_text()
            if text:
                print(f"Text found: {len(text)} characters")
                print("First 200 characters:")
                print(repr(text[:200]))
            else:
                print("No extractable text found")
            
            # Check for tables
            tables = page.extract_tables()
            if tables:
                print(f"Found {len(tables)} table(s)")
                for j, table in enumerate(tables):
                    print(f"Table {j+1}: {len(table)} rows, {len(table[0]) if table else 0} columns")
                    if table:
                        print("First few rows:")
                        for row_idx, row in enumerate(table[:3]):
                            print(f"  Row {row_idx+1}: {row}")
            else:
                print("No tables found")
            
            # Check for form fields
            try:
                # Get all objects on the page
                objects = page.objects
                print(f"Page objects: {len(objects)} total")
                for obj_type in ['char', 'line', 'rect', 'curve']:
                    if obj_type in objects:
                        print(f"  {obj_type}: {len(objects[obj_type])}")
            except:
                pass

def extract_with_coordinates(pdf_path):
    """
    Attempts to extract data using coordinate-based extraction.
    """
    print(f"\nAttempting coordinate-based extraction...")
    
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages[:2], 1):  # Check first 2 pages
            print(f"\n--- Page {i} ---")
            
            # Try to extract all characters with their positions
            chars = page.chars
            if chars:
                print(f"Found {len(chars)} character objects")
                
                # Group characters by line (similar y-coordinates)
                lines = {}
                for char in chars:
                    y = round(char['y0'])  # Round to group nearby characters
                    if y not in lines:
                        lines[y] = []
                    lines[y].append(char)
                
                # Sort lines by y-coordinate (top to bottom)
                sorted_lines = sorted(lines.items(), key=lambda x: -x[0])  # Negative for top-to-bottom
                
                print("Text by lines:")
                for y, line_chars in sorted_lines[:10]:  # Show first 10 lines
                    # Sort characters by x-coordinate (left to right)
                    line_chars.sort(key=lambda c: c['x0'])
                    line_text = ''.join(char['text'] for char in line_chars)
                    if line_text.strip():
                        print(f"  Y={y}: {repr(line_text.strip())}")
            else:
                print("No character objects found")

def main():
    pdf_filename = "input.pdf"
    pdf_path = os.path.join(os.path.dirname(__file__), pdf_filename)
    
    if not os.path.exists(pdf_path):
        print(f"PDF file not found: {pdf_path}")
        return
    
    analyze_pdf_structure(pdf_path)
    extract_with_coordinates(pdf_path)

if __name__ == "__main__":
    main()
