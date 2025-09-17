import pandas as pd
import glob

# Get the 7 most recent ACCURATE_KRA_extraction files
files = glob.glob('ACCURATE_KRA_extraction_20250916_17*.xlsx')
files.sort()

print('🔍 CHECKING MOST RECENT EXTRACTION FILES')
print('=' * 60)

for i, file in enumerate(files, 1):
    print(f'\n{i}. {file}')
    try:
        df = pd.read_excel(file)
        print(f'   Records: {len(df)}')
        if len(df) > 0:
            # Show first taxpayer name and PIN to verify uniqueness
            first_record = df.iloc[0]
            print(f'   First record: {first_record["Taxpayer Name"]} (PIN: {first_record["PIN"]})')
            
            # Count unique PINs
            unique_pins = df["PIN"].nunique()
            print(f'   Unique PINs: {unique_pins}')
    except Exception as e:
        print(f'   Error reading file: {e}')

print('\n📊 SUMMARY:')
if len(files) == 7:
    print('✅ Found 7 extraction files (one per PDF)')
else:
    print(f'⚠️ Found {len(files)} extraction files (expected 7)')

# Now combine them into one master file
print('\n📋 COMBINING ALL INDIVIDUAL RESULTS...')
all_dataframes = []
pdf_mapping = {
    '170235': 'input1.pdf',
    '170237': 'input2.pdf', 
    '170239': 'input3.pdf',
    '170242': 'input4.pdf',
    '170244': 'input5.pdf',
    '170247': 'input6.pdf',
    '170249': 'input7.pdf'
}

for file in files:
    df = pd.read_excel(file)
    # Extract timestamp from filename to map to PDF
    timestamp = file.split('_')[-1].replace('.xlsx', '')
    if timestamp in pdf_mapping:
        df['Source PDF'] = pdf_mapping[timestamp]
        all_dataframes.append(df)
        print(f'✅ Added {len(df)} records from {pdf_mapping[timestamp]}')

if all_dataframes:
    combined_df = pd.concat(all_dataframes, ignore_index=True)
    combined_df['Processing Order'] = range(1, len(combined_df) + 1)
    
    # Save final combined file
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    final_output = f"FINAL_INDIVIDUAL_COMBINED_{timestamp}.xlsx"
    combined_df.to_excel(final_output, index=False)
    
    print(f'\n🎉 COMBINED FILE CREATED!')
    print(f'📄 File: {final_output}')
    print(f'📊 Total Records: {len(combined_df)}')
    print(f'📁 PDFs: {combined_df["Source PDF"].nunique()}')
    
    # Check data quality by PDF
    print(f'\n📈 DATA BY PDF:')
    for pdf in sorted(combined_df['Source PDF'].unique()):
        pdf_data = combined_df[combined_df['Source PDF'] == pdf]
        print(f'  {pdf}: {len(pdf_data)} records')
        # Show sample record
        if len(pdf_data) > 0:
            sample = pdf_data.iloc[0]
            print(f'    Sample: {sample["Taxpayer Name"]} (PIN: {sample["PIN"]})')
