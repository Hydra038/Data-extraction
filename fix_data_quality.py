import pandas as pd
import re
from datetime import datetime

def fix_data_quality_issues():
    """Fix all identified data quality issues"""
    print("=== FIXING DATA QUALITY ISSUES ===")
    
    # Load the data
    df = pd.read_excel('FINAL_KRA_FORMATTED_ALL_7_PDFS_INPUT3_STATIONS_FIXED_20250917_105011.xlsx')
    print(f"Loaded {len(df)} records")
    
    # 1. FIX PIN FORMATS
    print("\n1. FIXING PIN FORMATS...")
    pin_fixes = 0
    
    for idx, row in df.iterrows():
        pin = str(row['PIN']) if pd.notna(row['PIN']) else ""
        
        # Fix common PIN format issues
        if pin and pin != 'nan':
            original_pin = pin
            
            # Fix lowercase letters at beginning (Ao -> A0, Po -> P0)
            if re.match(r'^[A-Za-z]o\d{8}[A-Za-z]$', pin):
                pin = pin[0].upper() + '0' + pin[2:]
                
            # Ensure first and last characters are uppercase
            if len(pin) == 11 and re.match(r'^[A-Za-z]\d{9}[A-Za-z]$', pin):
                pin = pin[0].upper() + pin[1:10] + pin[10].upper()
            
            if pin != original_pin:
                df.at[idx, 'PIN'] = pin
                pin_fixes += 1
                print(f"  Fixed PIN: {original_pin} -> {pin}")
    
    print(f"  Total PIN fixes: {pin_fixes}")
    
    # 2. REMOVE DUPLICATE RECORDS
    print("\n2. REMOVING DUPLICATE RECORDS...")
    initial_count = len(df)
    
    # Remove exact duplicates
    df = df.drop_duplicates()
    duplicates_removed = initial_count - len(df)
    print(f"  Removed {duplicates_removed} duplicate records")
    
    # 3. FIX CROSS-STATION TAXPAYER ISSUES
    print("\n3. FIXING CROSS-STATION ISSUES...")
    
    # Fix "LODWAR" taxpayer name appearing in wrong station
    lodwar_name_issues = df[(df['Taxpayer Name'] == 'LODWAR') & (df['Station'] != 'LODWAR')]
    if len(lodwar_name_issues) > 0:
        print(f"  Found {len(lodwar_name_issues)} records with 'LODWAR' name in wrong stations")
        for idx in lodwar_name_issues.index:
            # This is likely a data extraction error - taxpayer name got confused with station
            # We need to re-extract from original PDF
            print(f"    Row {idx}: 'LODWAR' name in {df.at[idx, 'Station']} station - needs manual review")
    
    # 4. VALIDATE STATION ASSIGNMENTS
    print("\n4. VALIDATING STATION ASSIGNMENTS...")
    
    # Check for taxpayers in multiple stations (excluding legitimate cases)
    taxpayer_stations = df.groupby('Taxpayer Name')['Station'].nunique()
    multi_station = taxpayer_stations[taxpayer_stations > 1]
    
    for taxpayer in multi_station.index:
        if pd.notna(taxpayer) and taxpayer not in ['nan', '']:
            taxpayer_records = df[df['Taxpayer Name'] == taxpayer]
            stations = taxpayer_records['Station'].unique()
            print(f"  ⚠️  {taxpayer}: appears in {list(stations)}")
            
            # For "Aic Lokichogio Health Center", the correct station should be LOKICHOGGIO
            if 'Aic Lokichogio Health Center' in taxpayer:
                correct_station = 'LOKICHOGGIO'
                wrong_records = taxpayer_records[taxpayer_records['Station'] != correct_station]
                for idx in wrong_records.index:
                    old_station = df.at[idx, 'Station']
                    df.at[idx, 'Station'] = correct_station
                    print(f"    Fixed: Row {idx} station {old_station} -> {correct_station}")
    
    # 5. CLEAN UP MISSING DATA
    print("\n5. CLEANING UP MISSING DATA...")
    
    # Count and report missing data
    missing_taxpayers = df['Taxpayer Name'].isna().sum()
    missing_pins = df['PIN'].isna().sum()
    print(f"  Missing taxpayer names: {missing_taxpayers}")
    print(f"  Missing PINs: {missing_pins}")
    
    # 6. FINAL VALIDATION
    print("\n6. FINAL VALIDATION...")
    
    # Recount valid PINs
    valid_pins = df[df['PIN'].str.match(r'^[A-Z]\d{9}[A-Z]$', na=False)]
    invalid_pins = df[~df['PIN'].str.match(r'^[A-Z]\d{9}[A-Z]$', na=False)]
    
    print(f"  Valid PINs: {len(valid_pins)}/{len(df)} ({len(valid_pins)/len(df)*100:.1f}%)")
    print(f"  Invalid PINs: {len(invalid_pins)}/{len(df)} ({len(invalid_pins)/len(df)*100:.1f}%)")
    
    # Check duplicates
    final_duplicates = df.duplicated().sum()
    print(f"  Remaining duplicates: {final_duplicates}")
    
    # Station distribution
    print(f"\n  Final station distribution:")
    for station in sorted(df['Station'].unique()):
        count = (df['Station'] == station).sum()
        unique_taxpayers = df[df['Station'] == station]['Taxpayer Name'].nunique()
        print(f"    {station}: {count} records, {unique_taxpayers} unique taxpayers")
    
    # 7. SAVE CORRECTED DATA
    print("\n7. SAVING CORRECTED DATA...")
    corrected_filename = f"FINAL_KRA_FORMATTED_ALL_7_PDFS_QUALITY_FIXED_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(corrected_filename, index=False)
    
    print(f"  ✅ Saved corrected data to: {corrected_filename}")
    print(f"  Final record count: {len(df)}")
    
    return corrected_filename, df

if __name__ == "__main__":
    result_file, df = fix_data_quality_issues()
    print(f"\n✅ DATA QUALITY FIXES COMPLETE")
    print(f"   Corrected file: {result_file}")
