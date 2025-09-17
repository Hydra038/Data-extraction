import os
import shutil
import subprocess
import pandas as pd
from datetime import datetime

def process_single_pdf_with_existing_parser(pdf_path, parser_script="accurate_kra_parser.py"):
    """Process a single PDF using the existing working parser"""
    print(f"\n📄 PROCESSING {pdf_path}")
    print("-" * 50)
    
    # Step 1: Copy the PDF to input.pdf (required by existing parser)
    print(f"  📋 Copying {pdf_path} to input.pdf...")
    if os.path.exists("input.pdf"):
        os.remove("input.pdf")
    shutil.copy2(pdf_path, "input.pdf")
    print("  ✅ Copy completed")
    
    # Step 2: Run the existing accurate parser
    print(f"  🎯 Running {parser_script}...")
    try:
        result = subprocess.run([
            "C:/Users/wisem/OneDrive/Desktop/Data Extraction/.venv/Scripts/python.exe",
            parser_script
        ], capture_output=True, text=True, cwd=os.getcwd())
        
        if result.returncode == 0:
            print("  ✅ Parser completed successfully")
        else:
            print(f"  ❌ Parser failed: {result.stderr}")
            return None
            
    except Exception as e:
        print(f"  ❌ Error running parser: {str(e)}")
        return None
    
    # Step 3: Check if results.xlsx was created
    if os.path.exists("results.xlsx"):
        # Read the results
        df = pd.read_excel("results.xlsx")
        
        # Add source information
        df['Source PDF'] = os.path.basename(pdf_path)
        
        # Save with unique name
        base_name = os.path.splitext(os.path.basename(pdf_path))[0]
        output_file = f"INDIVIDUAL_results_{base_name}.xlsx"
        df.to_excel(output_file, index=False)
        
        print(f"  📊 Extracted {len(df)} records")
        print(f"  💾 Saved as {output_file}")
        
        # Remove the temporary results.xlsx
        os.remove("results.xlsx")
        
        return df
    else:
        print("  ❌ No results.xlsx file created")
        return None

def main():
    """Process all 7 PDFs individually using the working parser"""
    print("🎯 INDIVIDUAL PDF PROCESSOR (Using Working Parser)")
    print("=" * 65)
    
    # Check for PDFs and parser
    pdf_files = [f"input{i}.pdf" for i in range(1, 8)]
    existing_pdfs = [pdf for pdf in pdf_files if os.path.exists(pdf)]
    
    if len(existing_pdfs) != 7:
        print(f"❌ Expected 7 PDFs, found {len(existing_pdfs)}")
        print(f"Missing: {set(pdf_files) - set(existing_pdfs)}")
        return
    
    if not os.path.exists("accurate_kra_parser.py"):
        print("❌ accurate_kra_parser.py not found!")
        return
    
    print(f"✅ All 7 PDFs found: {existing_pdfs}")
    print("✅ accurate_kra_parser.py found")
    
    all_dataframes = []
    processing_log = []
    
    # Process each PDF individually
    for i, pdf_file in enumerate(existing_pdfs, 1):
        try:
            print(f"\n🔄 PROCESSING {pdf_file} ({i}/7)")
            print("=" * 50)
            
            df = process_single_pdf_with_existing_parser(pdf_file)
            
            if df is not None:
                all_dataframes.append(df)
                
                # Quality metrics
                dates = df['Date'].notna().sum()
                amounts = df['Pre Amount'].notna().sum()
                officers = df['Officer'].notna().sum()
                pins = df['PIN'].notna().sum()
                
                processing_log.append({
                    'PDF': pdf_file,
                    'Records': len(df),
                    'Dates': dates,
                    'PINs': pins,
                    'Amounts': amounts,
                    'Officers': officers,
                    'Status': 'Success',
                    'Output File': f"INDIVIDUAL_results_{os.path.splitext(pdf_file)[0]}.xlsx"
                })
                
                print(f"  📈 Quality: {dates} dates, {pins} PINs, {amounts} amounts, {officers} officers")
                print(f"✅ SUCCESS: {pdf_file} processed!")
            else:
                processing_log.append({
                    'PDF': pdf_file,
                    'Records': 0,
                    'Dates': 0,
                    'PINs': 0,
                    'Amounts': 0,
                    'Officers': 0,
                    'Status': 'Failed - No data extracted',
                    'Output File': 'None'
                })
                print(f"❌ FAILED: {pdf_file}")
                
        except Exception as e:
            print(f"❌ ERROR processing {pdf_file}: {str(e)}")
            processing_log.append({
                'PDF': pdf_file,
                'Records': 0,
                'Status': f'Error: {str(e)}',
                'Output File': 'None'
            })
    
    # Clean up temporary input.pdf
    if os.path.exists("input.pdf"):
        os.remove("input.pdf")
        print("\n🧹 Cleaned up temporary input.pdf")
    
    # Combine all results
    if all_dataframes:
        print(f"\n📊 COMBINING RESULTS FROM {len(all_dataframes)} PDFS")
        print("=" * 60)
        
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        combined_df['Processing Order'] = range(1, len(combined_df) + 1)
        
        # Create final output file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_output = f"FINAL_INDIVIDUAL_ALL_7_PDFS_{timestamp}.xlsx"
        combined_df.to_excel(final_output, index=False)
        
        # Create processing log
        log_df = pd.DataFrame(processing_log)
        log_output = f"INDIVIDUAL_processing_log_{timestamp}.xlsx"
        log_df.to_excel(log_output, index=False)
        
        print(f"🎉 PROCESSING COMPLETE!")
        print(f"📊 Total Records: {len(combined_df)}")
        print(f"📁 PDFs Processed: {len(all_dataframes)}")
        print(f"💾 Final Output: {final_output}")
        print(f"📝 Processing Log: {log_output}")
        
        # Quality summary
        total_dates = combined_df['Date'].notna().sum()
        total_amounts = combined_df['Pre Amount'].notna().sum()
        total_officers = combined_df['Officer'].notna().sum()
        total_pins = combined_df['PIN'].notna().sum()
        total_names = combined_df['Taxpayer Name'].notna().sum()
        
        print(f"\n📈 OVERALL DATA QUALITY:")
        print(f"  • Dates: {total_dates}/{len(combined_df)} ({total_dates/len(combined_df)*100:.1f}%)")
        print(f"  • PINs: {total_pins}/{len(combined_df)} ({total_pins/len(combined_df)*100:.1f}%)")
        print(f"  • Names: {total_names}/{len(combined_df)} ({total_names/len(combined_df)*100:.1f}%)")
        print(f"  • Amounts: {total_amounts}/{len(combined_df)} ({total_amounts/len(combined_df)*100:.1f}%)")
        print(f"  • Officers: {total_officers}/{len(combined_df)} ({total_officers/len(combined_df)*100:.1f}%)")
        
        print(f"\n📋 PROCESSING LOG:")
        print("=" * 60)
        for log in processing_log:
            status_icon = "✅" if log['Status'] == 'Success' else "❌"
            print(f"{status_icon} {log['PDF']}: {log['Records']} records - {log['Status']}")
        
        # Show sample data from different PDFs
        print(f"\n💰 SAMPLE RECORDS FROM DIFFERENT PDFS:")
        print("=" * 60)
        for pdf in combined_df['Source PDF'].unique()[:3]:  # Show first 3 PDFs
            pdf_data = combined_df[combined_df['Source PDF'] == pdf].head(2)
            print(f"\n{pdf}:")
            for idx, row in pdf_data.iterrows():
                print(f"  • {row['Taxpayer Name']} (PIN: {row['PIN']})")
                if pd.notna(row['Pre Amount']):
                    print(f"    Amount: {row['Pre Amount']}")
                if pd.notna(row['Officer']):
                    print(f"    Officer: {row['Officer']}")
    
    else:
        print("❌ No data extracted from any PDF!")

if __name__ == "__main__":
    main()
