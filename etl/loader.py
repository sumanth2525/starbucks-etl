"""
Load module for bank statement processing.
Loads transformed data into SQL Server.
"""

import pandas as pd
from datetime import datetime
from typing import Optional, Dict
import logging
from db.db_connection import DatabaseConnection
import uuid

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BankStatementLoader:
    """Loads transformed transaction data into SQL Server."""
    
    def __init__(self, db_connection: DatabaseConnection = None):
        self.db_connection = db_connection or DatabaseConnection()
        self.run_id = None
    
    def load(self, df: pd.DataFrame, source_filename: str = None, 
             file_type: str = None) -> Dict:
        """
        Load transformed transactions into SQL Server.
        
        Args:
            df: Transformed transaction DataFrame
            source_filename: Source file name
            file_type: File type (CSV, Excel, PDF)
            
        Returns:
            Dictionary with load statistics
        """
        if df.empty:
            logger.warning("Empty DataFrame provided for loading")
            return {
                'rows_loaded': 0,
                'run_id': None,
                'status': 'Failed',
                'error_message': 'No data to load'
            }
        
        logger.info(f"Loading {len(df)} transactions into SQL Server")
        
        start_time = datetime.now()
        rows_loaded = 0
        error_message = None
        
        try:
            # Start ETL run log
            self.run_id = self._start_etl_run_log(source_filename, file_type, len(df), start_time)
            
            # Insert transactions
            rows_loaded = self._insert_transactions(df, source_filename)
            
            # Update ETL run log
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            self._update_etl_run_log(self.run_id, len(df), rows_loaded, end_time, 
                                    duration, 'Success', None)
            
            logger.info(f"Successfully loaded {rows_loaded} transactions")
            
            return {
                'rows_loaded': rows_loaded,
                'run_id': self.run_id,
                'status': 'Success',
                'error_message': None,
                'duration_seconds': duration
            }
            
        except Exception as e:
            error_message = str(e)
            logger.error(f"Error loading data: {error_message}")
            
            # Update ETL run log with error
            if self.run_id:
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                self._update_etl_run_log(self.run_id, len(df), 0, end_time, 
                                        duration, 'Failed', error_message)
            
            return {
                'rows_loaded': 0,
                'run_id': self.run_id,
                'status': 'Failed',
                'error_message': error_message,
                'duration_seconds': None
            }
    
    def _start_etl_run_log(self, source_filename: str, file_type: str, 
                           rows_extracted: int, start_time: datetime) -> int:
        """Create ETL run log entry."""
        try:
            query = """
                INSERT INTO ETLRunLog 
                (SourceFileName, FileType, RowsExtracted, RowsTransformed, RowsLoaded, 
                 StartTime, Status)
                OUTPUT INSERTED.RunID
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            
            conn = self.db_connection.get_connection()
            cursor = conn.cursor()
            cursor.execute(query, (
                source_filename or 'Unknown',
                file_type or 'Unknown',
                rows_extracted,
                rows_extracted,  # Assume all extracted are transformed
                0,  # Will be updated after load
                start_time,
                'Running'
            ))
            
            run_id = cursor.fetchone()[0]
            conn.commit()
            cursor.close()
            
            logger.info(f"Started ETL run log with RunID: {run_id}")
            return run_id
            
        except Exception as e:
            logger.error(f"Error creating ETL run log: {e}")
            return None
    
    def _update_etl_run_log(self, run_id: int, rows_transformed: int, 
                           rows_loaded: int, end_time: datetime, 
                           duration_seconds: float, status: str, 
                           error_message: Optional[str]):
        """Update ETL run log entry."""
        try:
            query = """
                UPDATE ETLRunLog
                SET RowsTransformed = ?,
                    RowsLoaded = ?,
                    EndTime = ?,
                    DurationSeconds = ?,
                    Status = ?,
                    ErrorMessage = ?
                WHERE RunID = ?
            """
            
            self.db_connection.execute_non_query(query, (
                rows_transformed,
                rows_loaded,
                end_time,
                int(duration_seconds),
                status,
                error_message,
                run_id
            ))
            
        except Exception as e:
            logger.error(f"Error updating ETL run log: {e}")
    
    def _insert_transactions(self, df: pd.DataFrame, source_filename: str = None) -> int:
        """Insert transactions into BankTransactions table."""
        conn = self.db_connection.get_connection()
        cursor = conn.cursor()
        
        rows_loaded = 0
        
        try:
            insert_query = """
                INSERT INTO BankTransactions 
                (TxnDateTime, Amount, Description, IsCredit, MerchantName, SourceFileName)
                VALUES (?, ?, ?, ?, ?, ?)
            """
            
            for _, row in df.iterrows():
                try:
                    # Convert boolean to bit (1 or 0)
                    is_credit = 1 if row['IsCredit'] else 0
                    
                    cursor.execute(insert_query, (
                        row['TxnDateTime'],
                        float(row['Amount']),
                        str(row['Description'])[:500],  # Truncate if too long
                        is_credit,
                        str(row.get('MerchantName', ''))[:200] if pd.notna(row.get('MerchantName')) else None,
                        source_filename or row.get('SourceFileName', None)
                    ))
                    rows_loaded += 1
                    
                except Exception as e:
                    logger.warning(f"Error inserting transaction: {e}")
                    continue
            
            conn.commit()
            logger.info(f"Inserted {rows_loaded} transactions")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error inserting transactions: {e}")
            raise
        finally:
            cursor.close()
        
        return rows_loaded
    
    def get_transactions(self, limit: int = 1000, 
                        start_date: datetime = None, 
                        end_date: datetime = None) -> pd.DataFrame:
        """Retrieve transactions from database."""
        try:
            query = "SELECT TOP (?) * FROM BankTransactions WHERE 1=1"
            params = [limit]
            
            if start_date:
                query += " AND TxnDateTime >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND TxnDateTime <= ?"
                params.append(end_date)
            
            query += " ORDER BY TxnDateTime DESC"
            
            results = self.db_connection.execute_query(query, tuple(params))
            return pd.DataFrame(results)
            
        except Exception as e:
            logger.error(f"Error retrieving transactions: {e}")
            return pd.DataFrame()
    
    def get_summary_stats(self) -> Dict:
        """Get summary statistics from database."""
        try:
            # Total credits and debits
            query = """
                SELECT 
                    SUM(CASE WHEN IsCredit = 1 THEN Amount ELSE 0 END) AS TotalCredits,
                    SUM(CASE WHEN IsCredit = 0 THEN Amount ELSE 0 END) AS TotalDebits,
                    COUNT(*) AS TotalTransactions
                FROM BankTransactions
            """
            
            results = self.db_connection.execute_query(query)
            if results:
                stats = results[0]
                stats['NetAmount'] = stats['TotalCredits'] - stats['TotalDebits']
                return stats
            
            return {'TotalCredits': 0, 'TotalDebits': 0, 'NetAmount': 0, 'TotalTransactions': 0}
            
        except Exception as e:
            logger.error(f"Error getting summary stats: {e}")
            return {'TotalCredits': 0, 'TotalDebits': 0, 'NetAmount': 0, 'TotalTransactions': 0}
    
    def get_top_merchants(self, limit: int = 10) -> pd.DataFrame:
        """Get top merchants by transaction count."""
        try:
            query = f"""
                SELECT TOP ({limit})
                    MerchantName,
                    COUNT(*) AS TransactionCount,
                    SUM(CASE WHEN IsCredit = 1 THEN Amount ELSE 0 END) AS TotalCredits,
                    SUM(CASE WHEN IsCredit = 0 THEN Amount ELSE 0 END) AS TotalDebits
                FROM BankTransactions
                WHERE MerchantName IS NOT NULL
                GROUP BY MerchantName
                ORDER BY TransactionCount DESC
            """
            
            results = self.db_connection.execute_query(query)
            return pd.DataFrame(results)
            
        except Exception as e:
            logger.error(f"Error getting top merchants: {e}")
            return pd.DataFrame()

