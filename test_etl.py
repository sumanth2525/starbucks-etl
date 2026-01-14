"""
Test script to verify ETL pipeline with sample data.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from etl.extractor import BankStatementExtractor
from etl.transformer import BankStatementTransformer
import pandas as pd

def test_etl():
    """Test the ETL pipeline with sample data."""
    print("=" * 60)
    print("Testing ETL Pipeline with Sample Data")
    print("=" * 60)
    
    # Test extraction
    print("\n1. Testing Extraction...")
    try:
        extractor = BankStatementExtractor()
        raw_df = extractor.extract("data/sample_bank_statement.csv", bank_format="auto")
        print(f"[OK] Extracted {len(raw_df)} rows")
        print(f"   Columns: {list(raw_df.columns)}")
        print(f"\n   First few rows:")
        print(raw_df.head())
    except Exception as e:
        print(f"[ERROR] Extraction failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Test transformation
    print("\n2. Testing Transformation...")
    try:
        transformer = BankStatementTransformer()
        transformed_df = transformer.transform(raw_df, "sample_bank_statement.csv")
        print(f"[OK] Transformed {len(transformed_df)} valid transactions")
        print(f"   Columns: {list(transformed_df.columns)}")
        print(f"\n   First few rows:")
        print(transformed_df.head())
        
        # Check for issues
        if transformed_df.empty:
            print("[ERROR] No transactions after transformation!")
            return
        
        # Check dates
        null_dates = transformed_df['TxnDateTime'].isna().sum()
        if null_dates > 0:
            print(f"[WARNING] {null_dates} rows have null dates")
        
        # Check amounts
        zero_amounts = (transformed_df['Amount'] == 0).sum()
        if zero_amounts > 0:
            print(f"[WARNING] {zero_amounts} rows have zero amounts")
        
        # Check credits vs debits
        credits = transformed_df['IsCredit'].sum()
        debits = (~transformed_df['IsCredit']).sum()
        print(f"\n   Summary:")
        print(f"   - Credits: {credits}")
        print(f"   - Debits: {debits}")
        print(f"   - Total Amount: ${transformed_df['Amount'].sum():,.2f}")
        
    except Exception as e:
        print(f"[ERROR] Transformation failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    print("\n" + "=" * 60)
    print("[OK] ETL Pipeline Test Complete!")
    print("=" * 60)

if __name__ == "__main__":
    test_etl()

