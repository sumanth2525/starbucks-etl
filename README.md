# Bank Statement ETL System

A web-based Python ETL (Extract, Transform, Load) system for processing bank statements and storing transactions in Microsoft SQL Server. Built with Flask backend and HTML/CSS/JavaScript frontend.

## 🎯 Features

- **Web-based UI**: Clean, modern HTML/CSS/JavaScript interface
- **File Upload**: Upload CSV, Excel, or PDF bank statements
- **ETL Processing**: Automated Extract, Transform, Load pipeline
- **Database Integration**: SQL Server (SSMS) integration
- **Real-time Progress**: See processing progress in real-time
- **Transaction Viewing**: View all processed transactions
- **Statistics**: View summary statistics and analytics
- **ETL Logs**: Track all ETL runs with detailed logs

## 📋 Prerequisites

1. **Python 3.8+** installed on your system
2. **Microsoft SQL Server** (Express, Standard, or Enterprise edition)
3. **SQL Server ODBC Driver** installed
4. **Git** (optional, for cloning the repository)

## 🚀 Installation

### Step 1: Install Python Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install required packages
pip install -r requirements.txt
```

### Step 2: Set Up SQL Server Database

1. **Open SQL Server Management Studio (SSMS)**
2. **Connect to your SQL Server instance** (e.g., `SUMANTH\SQLEXPRESS`)
3. **Run the setup script**: Open `COMPLETE_SETUP.sql` in SSMS and execute it
4. **Verify**: Database `BankETL` and tables are created

### Step 3: Run the Application

```bash
# Windows
python app.py

# Or use the batch file
run_app.bat

# Linux/Mac
python app.py
```

### Step 4: Access the Application

Open your web browser and navigate to:
```
http://localhost:5000
```

## 📖 Usage

### Step 1: Connect to Database

1. Open the application in your browser: `http://localhost:5000`
2. In the "Database Configuration" section:
   - Enter SQL Server: `SUMANTH\SQLEXPRESS` (or your server)
   - Enter Database Name: `BankETL`
   - Check "Use Windows Authentication" (or enter credentials)
   - Click "Connect to Database"
3. You should see "Connected to database successfully!" message

### Step 2: Upload and Process Bank Statement

1. In the "Upload Bank Statement" section:
   - Click "Choose File" and select your bank statement (CSV, Excel, or PDF)
   - Select bank format: `auto` (or choose a specific bank)
   - Click "Process ETL" button
2. Wait for processing to complete
3. You will see:
   - Progress bar showing processing status
   - Results showing rows extracted, transformed, and loaded
   - Sample of loaded transactions

### Step 3: View Results

- **Recent Transactions**: View all processed transactions
- **Statistics**: View summary statistics (credits, debits, net amount)
- **ETL Logs**: View all ETL run logs

## 🏗️ Project Structure

```
/project_root
├── app.py                 # Flask backend application
├── templates/
│   └── index.html         # HTML frontend
├── static/
│   ├── css/
│   │   └── style.css      # CSS styles
│   └── js/
│       └── app.js         # JavaScript for UI
├── etl/
│   ├── extractor.py       # Extract module
│   ├── transformer.py     # Transform module
│   └── loader.py          # Load module
├── db/
│   ├── db_connection.py   # Database connection
│   └── create_tables.sql  # SQL schema
├── utils/
│   └── merchant_extractor.py  # Merchant extraction
├── data/
│   ├── uploads/           # Uploaded files (temporary)
│   └── sample_bank_statement.csv  # Sample data
├── requirements.txt       # Python dependencies
└── README_FLASK.md       # This file
```

## 🔧 API Endpoints

### POST /api/connect-db
Connect to SQL Server database

**Request:**
```json
{
    "server": "SUMANTH\\SQLEXPRESS",
    "database": "BankETL",
    "use_windows_auth": true
}
```

### POST /api/process-etl
Process bank statement file through ETL pipeline

**Request:** Multipart form data
- `file`: Bank statement file (CSV, Excel, PDF)
- `bank_format`: Bank format (auto, chase, boa, wells_fargo, generic)

### GET /api/transactions
Get transactions from database

**Query Parameters:**
- `limit`: Number of transactions to retrieve (default: 100)

### GET /api/stats
Get summary statistics

### GET /api/etl-logs
Get ETL run logs

## 🗄️ Database Schema

### BankTransactions Table
- `TransactionID` (Primary Key)
- `TxnDateTime` (DateTime)
- `Amount` (Decimal)
- `Description` (NVARCHAR)
- `IsCredit` (Bit)
- `MerchantName` (NVARCHAR)
- `CreatedDate` (DateTime)
- `SourceFileName` (NVARCHAR)

### ETLRunLog Table
- `RunID` (Primary Key)
- `SourceFileName` (NVARCHAR)
- `FileType` (NVARCHAR)
- `RowsExtracted` (INT)
- `RowsTransformed` (INT)
- `RowsLoaded` (INT)
- `StartTime` (DateTime)
- `EndTime` (DateTime)
- `DurationSeconds` (INT)
- `Status` (NVARCHAR)
- `ErrorMessage` (NVARCHAR)
- `CreatedDate` (DateTime)

## 🐛 Troubleshooting

### Issue: "Database not connected"
**Solution:** 
- Click "Connect to Database" button in the UI
- Verify server name and database name are correct
- Check if SQL Server is running

### Issue: "No data extracted from file"
**Solution:**
- Check file format (CSV, Excel, PDF)
- Verify file has required columns (Date, Description, Amount)
- Try the sample file first: `data/sample_bank_statement.csv`

### Issue: "Connection refused"
**Solution:**
- Make sure Flask app is running
- Check if port 5000 is available
- Try accessing `http://localhost:5000`

### Issue: "Tables don't exist"
**Solution:**
- Run `COMPLETE_SETUP.sql` in SSMS
- Verify database `BankETL` exists
- Check if tables were created

## 📝 Configuration

### Database Configuration
Edit `app.py` to change default database settings:

```python
db_connection = DatabaseConnection(
    server="SUMANTH\\SQLEXPRESS",
    database="BankETL",
    trusted_connection=True
)
```

### File Upload Settings
Edit `app.py` to change upload settings:

```python
app.config['UPLOAD_FOLDER'] = 'data/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB
```

## 🚀 Deployment

### Development
```bash
python app.py
```

### Production
For production deployment, use a WSGI server like Gunicorn:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## 📄 License

This project is provided as-is for educational and personal use.

## 👤 Author

Created for bank statement processing and analytics.

---

**Happy ETL Processing! 💰📊**

