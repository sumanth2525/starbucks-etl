-- SQL Server Schema for Bank ETL Project
-- Creates BankTransactions and ETLRunLog tables
-- Run COMPLETE_SETUP.sql instead for full database setup

USE BankETL;
GO

-- Drop tables if they exist (for clean setup)
IF OBJECT_ID('BankTransactions', 'U') IS NOT NULL
    DROP TABLE BankTransactions;
GO

IF OBJECT_ID('ETLRunLog', 'U') IS NOT NULL
    DROP TABLE ETLRunLog;
GO

-- Create BankTransactions table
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

-- Create ETLRunLog table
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

-- Create indexes for better query performance
CREATE INDEX IX_BankTransactions_TxnDateTime ON BankTransactions(TxnDateTime);
CREATE INDEX IX_BankTransactions_MerchantName ON BankTransactions(MerchantName);
CREATE INDEX IX_BankTransactions_IsCredit ON BankTransactions(IsCredit);
CREATE INDEX IX_BankTransactions_SourceFileName ON BankTransactions(SourceFileName);
CREATE INDEX IX_ETLRunLog_StartTime ON ETLRunLog(StartTime);
CREATE INDEX IX_ETLRunLog_Status ON ETLRunLog(Status);
GO

-- Create a view for transaction summary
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

-- Create a view for merchant summary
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

PRINT 'Tables and indexes created successfully!';
GO

