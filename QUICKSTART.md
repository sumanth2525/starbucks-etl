# Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Set Up Database

1. Open SQL Server Management Studio (SSMS)
2. Connect to your server: `SUMANTH\SQLEXPRESS`
3. Run `COMPLETE_SETUP.sql` to create database and tables

### Step 3: Start the Application

```bash
# Windows
python app.py

# Or use batch file
run_app.bat
```

### Step 4: Open in Browser

Open your browser and go to:
```
http://localhost:5000
```

### Step 5: Connect to Database

1. In the UI, enter:
   - Server: `SUMANTH\SQLEXPRESS`
   - Database: `BankETL`
   - Check "Use Windows Authentication"
2. Click "Connect to Database"

### Step 6: Upload and Process

1. Click "Choose File" and select your bank statement
2. Select bank format: `auto`
3. Click "Process ETL" button
4. Wait for processing to complete
5. View results!

## ✅ That's It!

Your bank statements will be processed and stored in SQL Server automatically!

## 📝 Notes

- Files are temporarily stored in `data/uploads/`
- Files are automatically deleted after processing
- All transactions are stored in the `BankTransactions` table
- ETL logs are stored in the `ETLRunLog` table

---

**Happy Processing! 💰**

