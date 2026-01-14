-- =============================================
-- BANK STATEMENT ETL - COMPLETE DATABASE SETUP
-- Run this ENTIRE script in SQL Server Management Studio (SSMS)
-- Connect to: SUMANTH\SQLEXPRESS (Windows Authentication)
-- =============================================
-- Just copy everything below and paste into SSMS, then press F5
-- =============================================

-- =============================================
-- STEP 1: CREATE DATABASE
-- =============================================
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'BankETL')
BEGIN
    CREATE DATABASE BankETL;
    PRINT '✅ Database BankETL created successfully!';
END
ELSE
BEGIN
    PRINT 'ℹ️ Database BankETL already exists.';
END
GO

-- =============================================
-- STEP 2: USE THE DATABASE
-- =============================================
USE BankETL;
GO

-- =============================================
-- STEP 3: DROP EXISTING OBJECTS (if they exist)
-- =============================================
IF OBJECT_ID('vw_TransactionSummary', 'V') IS NOT NULL
    DROP VIEW vw_TransactionSummary;
GO

IF OBJECT_ID('vw_MerchantSummary', 'V') IS NOT NULL
    DROP VIEW vw_MerchantSummary;
GO

IF OBJECT_ID('BankTransactions', 'U') IS NOT NULL
BEGIN
    DROP TABLE BankTransactions;
    PRINT '✅ Dropped existing BankTransactions table';
END
GO

IF OBJECT_ID('ETLRunLog', 'U') IS NOT NULL
BEGIN
    DROP TABLE ETLRunLog;
    PRINT '✅ Dropped existing ETLRunLog table';
END
GO

-- =============================================
-- STEP 4: CREATE BankTransactions TABLE
-- =============================================
CREATE TABLE BankTransactions (
    TransactionID INT IDENTITY(1,1) PRIMARY KEY,
    TxnDateTime DATETIME NOT NULL,
    Amount DECIMAL(18, 2) NOT NULL,
    Description NVARCHAR(500) NOT NULL,
    IsCredit BIT NOT NULL,  -- 1 for credit, 0 for debit
    MerchantName NVARCHAR(200) NULL,
    CreatedDate DATETIME DEFAULT GETDATE(),
    SourceFileName NVARCHAR(255) NULL,
    CONSTRAINT CK_Amount CHECK (Amount <> 0)
);
GO

PRINT '✅ BankTransactions table created successfully!';
GO

-- =============================================
-- STEP 5: CREATE ETLRunLog TABLE
-- =============================================
CREATE TABLE ETLRunLog (
    RunID INT IDENTITY(1,1) PRIMARY KEY,
    SourceFileName NVARCHAR(255) NOT NULL,
    FileType NVARCHAR(50) NOT NULL,  -- PDF, CSV, Excel
    RowsExtracted INT NOT NULL,
    RowsTransformed INT NOT NULL,
    RowsLoaded INT NOT NULL,
    StartTime DATETIME NOT NULL,
    EndTime DATETIME NULL,
    DurationSeconds INT NULL,
    Status NVARCHAR(50) NOT NULL,  -- Success, Failed, Partial
    ErrorMessage NVARCHAR(MAX) NULL,
    CreatedDate DATETIME DEFAULT GETDATE()
);
GO

PRINT '✅ ETLRunLog table created successfully!';
GO

-- =============================================
-- STEP 6: CREATE INDEXES FOR PERFORMANCE
-- =============================================
CREATE INDEX IX_BankTransactions_TxnDateTime ON BankTransactions(TxnDateTime);
GO

CREATE INDEX IX_BankTransactions_MerchantName ON BankTransactions(MerchantName);
GO

CREATE INDEX IX_BankTransactions_IsCredit ON BankTransactions(IsCredit);
GO

CREATE INDEX IX_BankTransactions_SourceFileName ON BankTransactions(SourceFileName);
GO

CREATE INDEX IX_ETLRunLog_StartTime ON ETLRunLog(StartTime);
GO

CREATE INDEX IX_ETLRunLog_Status ON ETLRunLog(Status);
GO

PRINT '✅ Indexes created successfully!';
GO

-- =============================================
-- STEP 7: CREATE VIEWS FOR EASY QUERYING
-- =============================================

-- View for Transaction Summary by Date
CREATE VIEW vw_TransactionSummary AS
SELECT 
    CAST(TxnDateTime AS DATE) AS TransactionDate,
    SUM(CASE WHEN IsCredit = 1 THEN Amount ELSE 0 END) AS TotalCredits,
    SUM(CASE WHEN IsCredit = 0 THEN Amount ELSE 0 END) AS TotalDebits,
    SUM(CASE WHEN IsCredit = 1 THEN Amount ELSE -Amount END) AS NetAmount,
    COUNT(*) AS TransactionCount
FROM BankTransactions
GROUP BY CAST(TxnDateTime AS DATE);
GO

-- View for Merchant Summary
CREATE VIEW vw_MerchantSummary AS
SELECT 
    MerchantName,
    COUNT(*) AS TransactionCount,
    SUM(CASE WHEN IsCredit = 1 THEN Amount ELSE 0 END) AS TotalCredits,
    SUM(CASE WHEN IsCredit = 0 THEN Amount ELSE 0 END) AS TotalDebits,
    SUM(CASE WHEN IsCredit = 1 THEN Amount ELSE -Amount END) AS NetAmount
FROM BankTransactions
WHERE MerchantName IS NOT NULL
GROUP BY MerchantName;
GO

PRINT '✅ Views created successfully!';
GO

-- =============================================
-- STEP 8: VERIFY SETUP
-- =============================================
PRINT '';
PRINT '========================================';
PRINT 'DATABASE SETUP COMPLETE!';
PRINT '========================================';
PRINT '';

-- List all tables
PRINT 'Tables created:';
SELECT TABLE_NAME AS TableName
FROM INFORMATION_SCHEMA.TABLES 
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_NAME;

-- List all views
PRINT '';
PRINT 'Views created:';
SELECT TABLE_NAME AS ViewName
FROM INFORMATION_SCHEMA.VIEWS
ORDER BY TABLE_NAME;

-- List all indexes
PRINT '';
PRINT 'Indexes created:';
SELECT 
    t.name AS TableName,
    i.name AS IndexName,
    i.type_desc AS IndexType
FROM sys.indexes i
INNER JOIN sys.tables t ON i.object_id = t.object_id
WHERE i.type > 0 AND i.is_primary_key = 0
ORDER BY t.name, i.name;

-- Show table structures
PRINT '';
PRINT 'BankTransactions table structure:';
SELECT 
    COLUMN_NAME AS ColumnName,
    DATA_TYPE AS DataType,
    CHARACTER_MAXIMUM_LENGTH AS MaxLength,
    IS_NULLABLE AS IsNullable,
    COLUMN_DEFAULT AS DefaultValue
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME = 'BankTransactions'
ORDER BY ORDINAL_POSITION;

PRINT '';
PRINT 'ETLRunLog table structure:';
SELECT 
    COLUMN_NAME AS ColumnName,
    DATA_TYPE AS DataType,
    CHARACTER_MAXIMUM_LENGTH AS MaxLength,
    IS_NULLABLE AS IsNullable,
    COLUMN_DEFAULT AS DefaultValue
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME = 'ETLRunLog'
ORDER BY ORDINAL_POSITION;

PRINT '';
PRINT '========================================';
PRINT '✅ SETUP VERIFICATION COMPLETE!';
PRINT '========================================';
PRINT '';
PRINT 'Next steps:';
PRINT '1. Open Streamlit app: http://localhost:8501';
PRINT '2. Configure database connection:';
PRINT '   - Server: SUMANTH\SQLEXPRESS';
PRINT '   - Database: BankETL';
PRINT '   - Authentication: Windows Authentication';
PRINT '3. Click "Connect to Database"';
PRINT '4. Upload and process bank statements!';
PRINT '';
GO

