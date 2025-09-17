import pandas as pd

# Read the final accurate master file
df = pd.read_excel('FINAL_ACCURATE_ALL_7_PDFS_20250916_164705.xlsx')

print("🔍 DETAILED ANALYSIS OF FINAL FILE")
print("=" * 60)
print(f"Total Records: {len(df)}")
print(f"Columns: {list(df.columns)}")
print()

print("📊 ACTUAL DATA QUALITY BY PDF:")
print("=" * 60)

for pdf in sorted(df['Source PDF'].unique()):
    pdf_data = df[df['Source PDF'] == pdf]
    
    # Count non-null values for each column
    dates = pdf_data['Date'].notna().sum()
    amounts = pdf_data['Pre Amount'].notna().sum()
    officers = pdf_data['Officer'].notna().sum()
    pins = pdf_data['PIN'].notna().sum()
    names = pdf_data['Taxpayer Name'].notna().sum()
    
    print(f"{pdf}:")
    print(f"  Records: {len(pdf_data)}")
    print(f"  Dates: {dates}/{len(pdf_data)}")
    print(f"  PINs: {pins}/{len(pdf_data)}")
    print(f"  Names: {names}/{len(pdf_data)}")
    print(f"  Amounts: {amounts}/{len(pdf_data)}")
    print(f"  Officers: {officers}/{len(pdf_data)}")
    print()

print("📋 SAMPLE RECORDS FROM EACH PDF:")
print("=" * 60)

for pdf in sorted(df['Source PDF'].unique()):
    pdf_data = df[df['Source PDF'] == pdf]
    print(f"\n{pdf} - First 3 records:")
    for i, (idx, row) in enumerate(pdf_data.head(3).iterrows()):
        print(f"  {i+1}. {row['Taxpayer Name']}")
        print(f"     PIN: {row['PIN']}")
        print(f"     Date: {row['Date']}")
        print(f"     Amount: {row['Pre Amount']}")
        print(f"     Officer: {row['Officer']}")
        print()

print("🔍 CHECKING FOR PATTERN ISSUES:")
print("=" * 60)

# Check for common issues
empty_names = df[df['Taxpayer Name'].isna()].shape[0]
empty_dates = df[df['Date'].isna()].shape[0]
empty_officers = df[df['Officer'].isna()].shape[0]

print(f"Empty Taxpayer Names: {empty_names}")
print(f"Empty Dates: {empty_dates}")
print(f"Empty Officers: {empty_officers}")

# Show some examples of missing data
if empty_names > 0:
    print("\nRecords with missing names:")
    missing_names = df[df['Taxpayer Name'].isna()][['Source PDF', 'PIN', 'Date']].head(3)
    print(missing_names)

if empty_officers > 0:
    print(f"\nRecords with missing officers:")
    missing_officers = df[df['Officer'].isna()][['Source PDF', 'PIN', 'Taxpayer Name']].head(3)
    print(missing_officers)
