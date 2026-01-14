"""
Extract module for bank statement processing.
Supports PDF, CSV, and Excel file formats.
"""

import pandas as pd
import pdfplumber
import os
from typing import List, Dict, Optional
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BankStatementExtractor:
    """Extracts transaction data from bank statement files."""
    
    def __init__(self):
        self.supported_formats = ['.csv', '.xlsx', '.xls', '.pdf']
    
    def extract(self, file_path: str, bank_format: str = 'auto') -> pd.DataFrame:
        """
        Extract transactions from bank statement file.
        
        Args:
            file_path: Path to the bank statement file
            bank_format: Bank format ('chase', 'boa', 'wells_fargo', 'auto')
            
        Returns:
            DataFrame with raw transaction data
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        file_ext = file_path.suffix.lower()
        if file_ext not in self.supported_formats:
            raise ValueError(f"Unsupported file format: {file_ext}")
        
        logger.info(f"Extracting data from {file_path} (format: {bank_format})")
        
        if file_ext == '.pdf':
            return self._extract_from_pdf(file_path, bank_format)
        elif file_ext in ['.xlsx', '.xls']:
            return self._extract_from_excel(file_path, bank_format)
        elif file_ext == '.csv':
            return self._extract_from_csv(file_path, bank_format)
        else:
            raise ValueError(f"Unsupported file format: {file_ext}")
    
    def _extract_from_csv(self, file_path: Path, bank_format: str) -> pd.DataFrame:
        """Extract transactions from CSV file."""
        try:
            # Try different encodings
            encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    logger.info(f"Successfully read CSV with encoding: {encoding}")
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise ValueError("Could not read CSV with any encoding")
            
            # Detect bank format if auto
            if bank_format == 'auto':
                bank_format = self._detect_bank_format(df)
            
            # Standardize column names based on bank format
            df = self._standardize_columns(df, bank_format)
            
            return df
            
        except Exception as e:
            logger.error(f"Error extracting from CSV: {e}")
            raise
    
    def _extract_from_excel(self, file_path: Path, bank_format: str) -> pd.DataFrame:
        """Extract transactions from Excel file."""
        try:
            # Read Excel file
            df = pd.read_excel(file_path, engine='openpyxl')
            logger.info(f"Successfully read Excel file")
            
            # Detect bank format if auto
            if bank_format == 'auto':
                bank_format = self._detect_bank_format(df)
            
            # Standardize column names
            df = self._standardize_columns(df, bank_format)
            
            return df
            
        except Exception as e:
            logger.error(f"Error extracting from Excel: {e}")
            raise
    
    def _extract_from_pdf(self, file_path: Path, bank_format: str) -> pd.DataFrame:
        """Extract transactions from PDF file."""
        try:
            transactions = []
            
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    # Extract tables from PDF
                    tables = page.extract_tables()
                    for table in tables:
                        if table and len(table) > 1:
                            # Convert table to DataFrame
                            df_page = pd.DataFrame(table[1:], columns=table[0])
                            transactions.append(df_page)
            
            if not transactions:
                raise ValueError("No tables found in PDF")
            
            # Combine all pages
            df = pd.concat(transactions, ignore_index=True)
            
            # Detect bank format if auto
            if bank_format == 'auto':
                bank_format = self._detect_bank_format(df)
            
            # Standardize column names
            df = self._standardize_columns(df, bank_format)
            
            return df
            
        except Exception as e:
            logger.error(f"Error extracting from PDF: {e}")
            raise
    
    def _detect_bank_format(self, df: pd.DataFrame) -> str:
        """Detect bank format from DataFrame columns."""
        columns_lower = [col.lower() for col in df.columns]
        columns_str = ' '.join(columns_lower)
        
        # Chase Bank detection
        if any(keyword in columns_str for keyword in ['chase', 'transaction date', 'description', 'amount']):
            return 'chase'
        
        # Bank of America detection
        if any(keyword in columns_str for keyword in ['boa', 'bank of america', 'date', 'transaction']):
            return 'boa'
        
        # Wells Fargo detection
        if any(keyword in columns_str for keyword in ['wells fargo', 'posting date']):
            return 'wells_fargo'
        
        # Default to generic format
        return 'generic'
    
    def _standardize_columns(self, df: pd.DataFrame, bank_format: str) -> pd.DataFrame:
        """Standardize column names based on bank format."""
        df = df.copy()
        columns_lower = {col.lower(): col for col in df.columns}
        
        # Mapping for different bank formats
        column_mapping = {}
        
        if bank_format == 'chase':
            column_mapping = {
                'transaction_date': ['transaction date', 'date', 'transaction date/time'],
                'description': ['description', 'details', 'memo'],
                'amount': ['amount', 'transaction amount'],
                'type': ['type', 'transaction type', 'category']
            }
        elif bank_format == 'boa':
            column_mapping = {
                'transaction_date': ['date', 'transaction date', 'posting date'],
                'description': ['description', 'details', 'memo', 'payee'],
                'amount': ['amount', 'transaction amount', 'debit', 'credit'],
                'type': ['type', 'transaction type']
            }
        elif bank_format == 'wells_fargo':
            column_mapping = {
                'transaction_date': ['date', 'posting date', 'transaction date'],
                'description': ['description', 'details', 'memo'],
                'amount': ['amount', 'transaction amount'],
                'type': ['type', 'transaction type']
            }
        else:
            # Generic format - try common column names
            column_mapping = {
                'transaction_date': ['date', 'transaction date', 'posting date', 'txn date'],
                'description': ['description', 'details', 'memo', 'payee', 'merchant'],
                'amount': ['amount', 'transaction amount', 'debit', 'credit', 'value'],
                'type': ['type', 'transaction type', 'category']
            }
        
        # Create standardized DataFrame with same index as original
        standardized_df = pd.DataFrame(index=df.index)
        
        # Track which columns were mapped
        mapped_columns = {}
        
        for standard_col, possible_names in column_mapping.items():
            for possible_name in possible_names:
                if possible_name in columns_lower:
                    original_col = columns_lower[possible_name]
                    standardized_df[standard_col] = df[original_col]
                    mapped_columns[standard_col] = original_col
                    logger.info(f"Mapped '{original_col}' -> '{standard_col}'")
                    break
        
        # Check if we got at least the essential columns
        essential_columns = ['transaction_date', 'amount', 'description']
        found_essential = [col for col in essential_columns if col in standardized_df.columns]
        
        if len(found_essential) < 2:  # Need at least 2 essential columns
            logger.warning(f"Could not map essential columns. Found: {list(standardized_df.columns)}")
            logger.warning("Using original DataFrame with lowercase column names")
            # Return original DataFrame with lowercase column names
            df_lower = df.copy()
            df_lower.columns = [col.lower().replace(' ', '_') for col in df_lower.columns]
            return df_lower
        
        # If we have rows but some columns are missing, that's okay - they'll be handled in transformer
        logger.info(f"Standardized columns: {list(standardized_df.columns)}")
        return standardized_df

