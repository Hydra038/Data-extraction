import os
import shutil
import subprocess
import pandas as pd

def quick_test_fresh_extraction():
    """Quick test to prove fresh extraction works"""
    print("🎯 QUICK TEST: FRESH EXTRACTION")
    print("=" * 40)
    
    # Step 1: Clear cache and setup
    print("1. 🧹 Clearing cache...")
    if os.path.exists("all_extracted_text"):
        shutil.rmtree("all_extracted_text")
        print("   ✅ Cache cleared")
    else:
        print("   ℹ️ No cache to clear")
    
    # Step 2: Test with input1.pdf
    pdf_file = "input1.pdf"
    if os.path.exists(pdf_file):
        print(f"2. 📋 Testing with {pdf_file}...")
        
        # Copy to input.pdf
        if os.path.exists("input.pdf"):
            os.remove("input.pdf")
        shutil.copy2(pdf_file, "input.pdf")
        print("   ✅ PDF ready")
        
        # Step 3: Run OCR extraction using robust extractor
        print("3. 🔍 Running OCR extraction...")
        try:
            result = subprocess.run([
                "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
                "robust_ocr_extractor.py"
            ], capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0:
                print("   ✅ OCR completed")
                # Check what was created
                if os.path.exists("all_extracted_text"):
                    files = os.listdir("all_extracted_text")
                    print(f"   📄 Created {len(files)} text files")
                    
                    # Show sample from first file
                    if files:
                        first_file = sorted(files)[0]
                        with open(f"all_extracted_text/{first_file}", 'r', encoding='utf-8') as f:
                            sample = f.read()[:200]
                        print(f"   📝 Sample text: {sample}...")
                else:
                    print("   ❌ No text files created")
                    return False
            else:
                print(f"   ❌ OCR failed: {result.stderr[:200]}")
                return False
        except Exception as e:
            print(f"   ❌ OCR error: {e}")
            return False
        
        # Step 4: Run parser
        print("4. 🎯 Running parser...")
        try:
            result = subprocess.run([
                "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
                "accurate_kra_parser.py"
            ], capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                print("   ✅ Parser completed")
                
                # Find result file
                result_files = [f for f in os.listdir('.') if f.startswith('ACCURATE_KRA_extraction_') and f.endswith('.xlsx')]
                if result_files:
                    latest = max(result_files, key=os.path.getmtime)
                    df = pd.read_excel(latest)
                    print(f"   📊 Found {len(df)} records")
                    if len(df) > 0:
                        first = df.iloc[0]
                        print(f"   🎯 First: {first['Taxpayer Name']} (PIN: {first['PIN']})")
                        
                        # Save with timestamp
                        test_file = f"TEST_input1_extraction_{pd.Timestamp.now().strftime('%H%M%S')}.xlsx"
                        df.to_excel(test_file, index=False)
                        print(f"   💾 Saved as {test_file}")
                        return True
                else:
                    print("   ❌ No result file found")
                    return False
            else:
                print(f"   ❌ Parser failed: {result.stderr[:200]}")
                return False
        except Exception as e:
            print(f"   ❌ Parser error: {e}")
            return False
    else:
        print(f"❌ {pdf_file} not found")
        return False

def test_different_pdf():
    """Test with a different PDF to see if we get different data"""
    print("\n🎯 TEST 2: DIFFERENT PDF")
    print("=" * 40)
    
    # Clear cache again
    if os.path.exists("all_extracted_text"):
        shutil.rmtree("all_extracted_text")
        print("1. 🧹 Cache cleared")
    
    # Test with input2.pdf
    pdf_file = "input2.pdf"
    if os.path.exists(pdf_file):
        print(f"2. 📋 Testing with {pdf_file}...")
        
        if os.path.exists("input.pdf"):
            os.remove("input.pdf")
        shutil.copy2(pdf_file, "input.pdf")
        
        # Quick OCR and parse
        try:
            # OCR
            result = subprocess.run([
                "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
                "robust_ocr_extractor.py"
            ], capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0:
                # Parse
                result = subprocess.run([
                    "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
                    "accurate_kra_parser.py"
                ], capture_output=True, text=True, timeout=60)
                
                if result.returncode == 0:
                    result_files = [f for f in os.listdir('.') if f.startswith('ACCURATE_KRA_extraction_') and f.endswith('.xlsx')]
                    if result_files:
                        latest = max(result_files, key=os.path.getmtime)
                        df = pd.read_excel(latest)
                        if len(df) > 0:
                            first = df.iloc[0]
                            print(f"   🎯 First: {first['Taxpayer Name']} (PIN: {first['PIN']})")
                            return first['Taxpayer Name'], first['PIN']
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    return None, None

if __name__ == "__main__":
    print("🔬 TESTING FRESH OCR EXTRACTION")
    print("=" * 50)
    
    # Test 1
    test1_success = quick_test_fresh_extraction()
    
    if test1_success:
        # Test 2 with different PDF
        name2, pin2 = test_different_pdf()
        
        print("\n📊 COMPARISON RESULTS:")
        print("=" * 40)
        print("This will show if the fix works:")
        print("- If both tests show the SAME name/PIN = Issue persists")
        print("- If tests show DIFFERENT names/PINs = ✅ Fix works!")
    
    # Cleanup
    if os.path.exists("input.pdf"):
        os.remove("input.pdf")
