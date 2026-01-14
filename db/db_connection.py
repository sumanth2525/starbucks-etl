"""
Database connection module for SQL Server.
Handles connection to Microsoft SQL Server using pyodbc.
"""

import pyodbc
import os
from typing import Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Manages SQL Server database connections."""
    
    def __init__(self, server: str = None, database: str = None, 
                 username: str = None, password: str = None,
                 driver: str = "ODBC Driver 17 for SQL Server",
                 trusted_connection: bool = True):
        """
        Initialize database connection parameters.
        
        Args:
            server: SQL Server instance (e.g., 'localhost' or 'localhost\\SQLEXPRESS')
            database: Database name
            username: SQL Server username (if not using Windows Authentication)
            password: SQL Server password (if not using Windows Authentication)
            driver: ODBC driver name
            trusted_connection: Use Windows Authentication if True
        """
        self.server = server or os.getenv('SQL_SERVER', 'localhost\\SQLEXPRESS')
        self.database = database or os.getenv('SQL_DATABASE', 'BankETL')
        self.username = username or os.getenv('SQL_USERNAME')
        self.password = password or os.getenv('SQL_PASSWORD')
        self.driver = driver or os.getenv('SQL_DRIVER', 'ODBC Driver 17 for SQL Server')
        self.trusted_connection = trusted_connection
        self.connection = None
        
    def get_connection_string(self) -> str:
        """Build connection string for SQL Server."""
        if self.trusted_connection and not self.username:
            # Windows Authentication
            conn_str = (
                f"DRIVER={{{self.driver}}};"
                f"SERVER={self.server};"
                f"DATABASE={self.database};"
                f"Trusted_Connection=yes;"
            )
        else:
            # SQL Server Authentication
            conn_str = (
                f"DRIVER={{{self.driver}}};"
                f"SERVER={self.server};"
                f"DATABASE={self.database};"
                f"UID={self.username};"
                f"PWD={self.password};"
            )
        return conn_str
    
    def connect(self) -> pyodbc.Connection:
        """Establish connection to SQL Server."""
        try:
            conn_str = self.get_connection_string()
            self.connection = pyodbc.connect(conn_str, timeout=30)
            logger.info(f"Connected to SQL Server: {self.server}/{self.database}")
            return self.connection
        except pyodbc.Error as e:
            logger.error(f"Error connecting to SQL Server: {e}")
            raise
    
    def get_connection(self) -> pyodbc.Connection:
        """Get existing connection or create new one."""
        if self.connection is None:
            return self.connect()
        try:
            # Test if connection is still alive
            cursor = self.connection.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
            return self.connection
        except pyodbc.Error:
            # Connection is dead, create new one
            logger.warning("Connection lost, reconnecting...")
            self.connection = None
            return self.connect()
    
    def close(self):
        """Close database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None
            logger.info("Database connection closed")
    
    def execute_query(self, query: str, params: tuple = None) -> list:
        """Execute a SELECT query and return results."""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            columns = [column[0] for column in cursor.description]
            results = [dict(zip(columns, row)) for row in cursor.fetchall()]
            return results
        except pyodbc.Error as e:
            logger.error(f"Error executing query: {e}")
            raise
        finally:
            cursor.close()
    
    def execute_non_query(self, query: str, params: tuple = None):
        """Execute INSERT, UPDATE, DELETE queries."""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            conn.commit()
            return cursor.rowcount
        except pyodbc.Error as e:
            conn.rollback()
            logger.error(f"Error executing non-query: {e}")
            raise
        finally:
            cursor.close()
    
    def execute_script(self, script: str):
        """Execute a SQL script (may contain multiple statements)."""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            # Split script by GO statements (SQL Server batch separator)
            batches = [batch.strip() for batch in script.split('GO') if batch.strip()]
            for batch in batches:
                cursor.execute(batch)
            conn.commit()
            logger.info(f"Executed {len(batches)} SQL batch(es)")
        except pyodbc.Error as e:
            conn.rollback()
            logger.error(f"Error executing script: {e}")
            raise
        finally:
            cursor.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self.connect()
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


def get_db_connection() -> DatabaseConnection:
    """Factory function to get database connection instance."""
    return DatabaseConnection()

