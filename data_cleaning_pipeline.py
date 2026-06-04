import pandas as pd
import numpy as np
import zipfile
import xml.etree.ElementTree as ET

# ================================================================
# STEP 1: LOAD THE FILE
# ================================================================
# Note: This file cannot be opened directly with openpyxl (strict OOXML format)
# So we will parse it manually

def load_strict_xlsx(filepath):
    """Loads a strict OOXML xlsx file into a pandas DataFrame"""
    with zipfile.ZipFile(filepath) as z:
        # Read shared strings (text values)
        ss_xml = z.read('xl/sharedStrings.xml').decode('utf-8')
        ss_root = ET.fromstring(ss_xml)
        ns = {'ns': 'http://purl.oclc.org/ooxml/spreadsheetml/main'}
        shared_strings = []
        for si in ss_root.findall('.//ns:si', ns):
            t_elements = si.findall('.//ns:t', ns)
            text = ''.join(t.text or '' for t in t_elements)
            shared_strings.append(text)
        
        # Read sheet data
        sheet_xml = z.read('xl/worksheets/sheet1.xml').decode('utf-8')
        sheet_root = ET.fromstring(sheet_xml)
        rows_data = []
        for row in sheet_root.findall('.//ns:row', ns):
            row_vals = []
            for cell in row.findall('ns:c', ns):
                t = cell.get('t')
                v_el = cell.find('ns:v', ns)
                if v_el is None:
                    row_vals.append(None)
                elif t == 's':
                    row_vals.append(shared_strings[int(v_el.text)])
                else:
                    row_vals.append(v_el.text)
            rows_data.append(row_vals)
    
    return pd.DataFrame(rows_data[1:], columns=rows_data[0])

print("=" * 60)
print("DATA CLEANING AND PREPROCESSING PIPELINE")
print("=" * 60)

# Load the file
df = load_strict_xlsx(r'C:\incodevision\test.xlsx')
print(f"\n✅ File loaded successfully: {df.shape[0]} rows, {df.shape[1]} columns")
print(f"   Columns: {df.columns.tolist()}")

# ================================================================
# STEP 2: IDENTIFY PROBLEMS IN THE DATA (EDA)
# ================================================================
print("\n" + "=" * 60)
print("STEP 2: IDENTIFYING DATA PROBLEMS")
print("=" * 60)

print(f"\n📊 Total rows: {len(df)}")
print(f"📊 Missing values:\n{df.isnull().sum()}")
print(f"\n📊 Duplicate rows: {df.duplicated().sum()}")

# Check for invalid values in Employment_Status column
valid_emp = ['EMP', 'Self-employed', 'Unemployed', 'employed', 'retired', 'Employed', 'Business', 'Student']
corrupted = ~df['Employment_Status'].isin(valid_emp)
print(f"\n⚠️  Corrupted/shifted rows (column mismatch): {corrupted.sum()}")

# ================================================================
# STEP 3: START CLEANING
# ================================================================
print("\n" + "=" * 60)
print("STEP 3: DATA CLEANING")
print("=" * 60)

df_clean = df.copy()

# --- 3a. Remove corrupted rows ---
df_clean = df_clean[df_clean['Employment_Status'].isin(valid_emp)].copy()
print(f"\n✅ Corrupted rows removed: {len(df) - len(df_clean)} rows dropped")
print(f"   Remaining rows: {len(df_clean)}")

# --- 3b. Standardize inconsistent values ---
df_clean['Employment_Status'] = df_clean['Employment_Status'].str.strip()
df_clean['Employment_Status'] = df_clean['Employment_Status'].replace({
    'EMP': 'Employed',
    'employed': 'Employed',
    'retired': 'Retired',
})
print(f"\n✅ Employment_Status standardized: {df_clean['Employment_Status'].unique().tolist()}")

# --- 3c. Convert numeric columns ---
numeric_cols = ['Age', 'Income', 'Credit_Score', 'Credit_Utilization',
                'Missed_Payments', 'Delinquent_Account', 'Loan_Balance',
                'Debt_to_Income_Ratio', 'Account_Tenure']
for col in numeric_cols:
    df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce')
print(f"\n✅ Numeric columns converted: {numeric_cols}")

# --- 3d. Handle missing values ---
# Numeric columns - fill with median
for col in ['Loan_Balance', 'Account_Tenure', 'Credit_Score']:
    if df_clean[col].isnull().sum() > 0:
        median_val = df_clean[col].median()
        df_clean[col] = df_clean[col].fillna(median_val)
        print(f"\n✅ {col}: missing values filled with median ({median_val:.1f})")

# Categorical columns - fill with 'Unknown'
for col in ['Month_5', 'Month_6']:
    if df_clean[col].isnull().sum() > 0:
        df_clean[col] = df_clean[col].fillna('Unknown')
        print(f"\n✅ {col}: missing values filled with 'Unknown'")

# --- 3e. Remove duplicates ---
before = len(df_clean)
df_clean = df_clean.drop_duplicates()
print(f"\n✅ Duplicate rows removed: {before - len(df_clean)}")

# ================================================================
# STEP 4: FINAL CHECK
# ================================================================
print("\n" + "=" * 60)
print("STEP 4: FINAL DATASET CHECK")
print("=" * 60)
print(f"\n📊 Clean dataset shape: {df_clean.shape}")
print(f"\n📊 Missing values after cleaning:")
print(df_clean.isnull().sum())
print(f"\n📊 Data Types:")
print(df_clean.dtypes)
print(f"\n📊 Sample data (first 3 rows):")
print(df_clean.head(3).to_string())

# ================================================================
# STEP 5: SAVE THE CLEANED FILE
# ================================================================
df_clean.to_csv('cleaned_delinquency_dataset.csv', index=False)
print("\n\n✅ ✅ ✅ CLEAN DATASET SAVED SUCCESSFULLY!")
print("   File: cleaned_delinquency_dataset.csv")
print(f"   Total clean rows: {len(df_clean)}")