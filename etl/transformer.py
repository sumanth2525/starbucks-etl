"""
Transform module for bank statement processing.
Cleans and normalizes transaction data.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Optional
import logging
import re
from utils.merchant_extractor import get_merchant_extractor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BankStatementTransformer:
    """Transforms raw bank statement data into standardized format."""
    
    def __init__(self):
        self.merchant_extractor = get_merchant_extractor()
    
    def transform(self, df: pd.DataFrame, source_filename: str = None) -> pd.DataFrame:
        """
        Transform raw transaction data into standardized format.
        
        Args:
            df: Raw transaction DataFrame
            source_filename: Source file name for tracking
            
        Returns:
            Transformed DataFrame with standardized schema
        """
        if df.empty:
            logger.warning("Empty DataFrame provided for transformation")
            return self._create_empty_output_df()
        
        logger.info(f"Transforming {len(df)} transactions")
        
        # Create output DataFrame
        output_df = pd.DataFrame()
        
        # Normalize column names to lowercase with underscores
        df_columns_lower = {col.lower().replace(' ', '_'): col for col in df.columns}
        
        # Find date column
        date_col = None
        for possible_name in ['transaction_date', 'date', 'txn_date', 'transaction_date/time', 'posting_date']:
            if possible_name in df_columns_lower:
                date_col = df_columns_lower[possible_name]
                break
        
        # Parse transaction date
        if date_col:
            output_df['TxnDateTime'] = df[date_col].apply(lambda x: self._parse_date(x))
        else:
            # Try to find any date-like column
            date_col = next((col for col in df.columns if 'date' in col.lower() or 'time' in col.lower()), None)
            if date_col:
                output_df['TxnDateTime'] = df[date_col].apply(lambda x: self._parse_date(x))
            else:
                logger.warning("No date column found, using current date")
                output_df['TxnDateTime'] = datetime.now()
        
        # Find amount column
        amount_col = None
        for possible_name in ['amount', 'transaction_amount', 'value']:
            if possible_name in df_columns_lower:
                amount_col = df_columns_lower[possible_name]
                break
        if not amount_col:
            amount_col = next((col for col in df.columns if 'amount' in col.lower() or 'value' in col.lower()), None)
        
        # Find type column
        type_col = None
        for possible_name in ['type', 'transaction_type', 'category']:
            if possible_name in df_columns_lower:
                type_col = df_columns_lower[possible_name]
                break
        if not type_col:
            type_col = next((col for col in df.columns if col.lower() == 'type'), None)
        
        # Parse amount and determine credit/debit
        if amount_col:
            amount_data = df.apply(
                lambda row: self._parse_amount(
                    row.get(amount_col) if amount_col in df.columns else None,
                    row.get(type_col) if type_col and type_col in df.columns else None
                ), 
                axis=1
            )
        else:
            logger.error("No amount column found!")
            amount_data = [(0.0, False)] * len(df)
        
        output_df['Amount'] = [x[0] for x in amount_data]
        output_df['IsCredit'] = [x[1] for x in amount_data]
        
        # Find description column
        desc_col = None
        for possible_name in ['description', 'details', 'memo', 'payee', 'merchant', 'note']:
            if possible_name in df_columns_lower:
                desc_col = df_columns_lower[possible_name]
                break
        if not desc_col:
            desc_col = next((col for col in df.columns if 'desc' in col.lower() or 'memo' in col.lower() or 'detail' in col.lower()), None)
        
        # Get description
        if desc_col:
            output_df['Description'] = df[desc_col].apply(lambda x: self._clean_description(x))
        else:
            logger.warning("No description column found, using empty string")
            output_df['Description'] = ''
        
        # Extract merchant name
        output_df['MerchantName'] = output_df['Description'].apply(
            lambda desc: self.merchant_extractor.extract_merchant(desc)
        )
        
        # Add source filename if provided
        if source_filename:
            output_df['SourceFileName'] = source_filename
        
        # Remove rows with invalid data
        output_df = self._remove_invalid_rows(output_df)
        
        # Remove duplicates
        output_df = self._remove_duplicates(output_df)
        
        logger.info(f"Transformed {len(output_df)} valid transactions")
        
        return output_df
    
    def _parse_date(self, date_value) -> Optional[datetime]:
        """Parse date from various formats."""
        if pd.isna(date_value) or date_value is None:
            return None
        
        # Convert to string if not already
        if not isinstance(date_value, str):
            date_value = str(date_value)
        
        # Common date formats
        date_formats = [
            '%Y-%m-%d',
            '%m/%d/%Y',
            '%d/%m/%Y',
            '%Y/%m/%d',
            '%m-%d-%Y',
            '%d-%m-%Y',
            '%Y-%m-%d %H:%M:%S',
            '%m/%d/%Y %H:%M:%S',
            '%d/%m/%Y %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%m/%d/%Y %H:%M',
            '%d/%m/%Y %H:%M',
        ]
        
        for date_format in date_formats:
            try:
                return datetime.strptime(date_value.strip(), date_format)
            except (ValueError, AttributeError):
                continue
        
        # Try pandas to_datetime as fallback
        try:
            return pd.to_datetime(date_value)
        except:
            logger.warning(f"Could not parse date: {date_value}")
            return None
    
    def _parse_amount(self, amount_value, type_value=None) -> tuple:
        """
        Parse amount and determine if it's a credit or debit.
        
        Args:
            amount_value: The amount value to parse
            type_value: Optional type indicator (e.g., "Credit", "Debit")
        
        Returns:
            Tuple of (amount, is_credit) where amount is always positive
        """
        if pd.isna(amount_value) or amount_value is None:
            return (0.0, False)
        
        # Convert to string if not already
        if isinstance(amount_value, (int, float)):
            amount = float(amount_value)
        else:
            # Remove currency symbols and commas
            amount_str = str(amount_value).replace('$', '').replace(',', '').strip()
            # Remove parentheses and negative signs (we'll determine credit/debit from type or sign)
            amount_str = amount_str.replace('(', '').replace(')', '').replace('-', '').strip()
            try:
                amount = float(amount_str)
            except ValueError:
                logger.warning(f"Could not parse amount: {amount_value}")
                return (0.0, False)
        
        # Determine credit/debit
        # First, check if type column indicates credit/debit
        if type_value is not None and not pd.isna(type_value):
            type_str = str(type_value).strip().upper()
            if 'CREDIT' in type_str:
                is_credit = True
            elif 'DEBIT' in type_str:
                is_credit = False
            else:
                # Fallback: assume debit for positive amounts
                is_credit = False
        else:
            # No type column, check original amount sign
            # Check the original amount_value to see if it was negative
            if isinstance(amount_value, (int, float)):
                original_amount = float(amount_value)
                is_credit = original_amount < 0
                amount = abs(original_amount)
            else:
                # Check if original string had negative sign or parentheses
                amount_str_orig = str(amount_value).replace('$', '').replace(',', '').strip()
                is_credit = amount_str_orig.startswith('-') or amount_str_orig.startswith('(')
        # Ensure amount is always positive
        amount = abs(amount)
        
        return (round(amount, 2), is_credit)
    
    def _clean_description(self, description) -> str:
        """Clean and normalize transaction description."""
        if pd.isna(description) or description is None:
            return ''
        
        # Convert to string
        description = str(description)
        
        # Remove extra whitespace
        description = re.sub(r'\s+', ' ', description)
        
        # Trim
        description = description.strip()
        
        return description
    
    def _remove_invalid_rows(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove rows with invalid data."""
        # Remove rows with null dates
        df = df[df['TxnDateTime'].notna()]
        
        # Remove rows with zero or null amounts
        df = df[df['Amount'] > 0]
        
        # Remove rows with empty descriptions
        df = df[df['Description'].notna()]
        df = df[df['Description'].str.strip() != '']
        
        return df
    
    def _remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate transactions."""
        # Identify duplicates based on date, amount, and description
        # Keep first occurrence
        before_count = len(df)
        df = df.drop_duplicates(
            subset=['TxnDateTime', 'Amount', 'Description', 'IsCredit'],
            keep='first'
        )
        after_count = len(df)
        
        if before_count > after_count:
            logger.info(f"Removed {before_count - after_count} duplicate transactions")
        
        return df
    
    def _create_empty_output_df(self) -> pd.DataFrame:
        """Create empty DataFrame with correct schema."""
        return pd.DataFrame(columns=[
            'TxnDateTime',
            'Amount',
            'Description',
            'IsCredit',
            'MerchantName',
            'SourceFileName'
        ])

