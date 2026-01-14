"""
Flask Backend for Bank Statement ETL Application
"""

from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
import os
from datetime import datetime
import traceback

from etl.extractor import BankStatementExtractor
from etl.transformer import BankStatementTransformer
from etl.loader import BankStatementLoader
from db.db_connection import DatabaseConnection

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'data/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['SECRET_KEY'] = 'your-secret-key-here'

# Allowed file extensions
ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls', 'pdf'}

# Global database connection
db_connection = None
loader = None


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """Render main page."""
    return render_template('index.html')


@app.route('/api/connect-db', methods=['POST'])
def connect_database():
    """Connect to database."""
    global db_connection, loader
    
    try:
        data = request.json
        server = data.get('server', 'localhost\\SQLEXPRESS')
        database = data.get('database', 'BankETL')
        use_windows_auth = data.get('use_windows_auth', True)
        username = data.get('username')
        password = data.get('password')
        
        db_connection = DatabaseConnection(
            server=server,
            database=database,
            username=username if not use_windows_auth else None,
            password=password if not use_windows_auth else None,
            trusted_connection=use_windows_auth
        )
        db_connection.connect()
        loader = BankStatementLoader(db_connection)
        
        return jsonify({
            'status': 'success',
            'message': 'Connected to database successfully!'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Connection failed: {str(e)}'
        }), 500


@app.route('/api/process-etl', methods=['POST'])
def process_etl():
    """Process ETL pipeline."""
    global db_connection, loader
    
    if not db_connection or not loader:
        return jsonify({
            'status': 'error',
            'message': 'Database not connected. Please connect to database first.'
        }), 400
    
    if 'file' not in request.files:
        return jsonify({
            'status': 'error',
            'message': 'No file uploaded'
        }), 400
    
    file = request.files['file']
    bank_format = request.form.get('bank_format', 'auto')
    
    if file.filename == '':
        return jsonify({
            'status': 'error',
            'message': 'No file selected'
        }), 400
    
    if not allowed_file(file.filename):
        return jsonify({
            'status': 'error',
            'message': 'Invalid file type. Allowed: CSV, Excel, PDF'
        }), 400
    
    try:
        # Create upload directory if it doesn't exist
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], f"{timestamp}_{filename}")
        file.save(filepath)
        
        # Extract
        extractor = BankStatementExtractor()
        raw_df = extractor.extract(filepath, bank_format)
        
        if raw_df.empty:
            return jsonify({
                'status': 'error',
                'message': 'No data extracted from file. Please check the file format.'
            }), 400
        
        # Transform
        transformer = BankStatementTransformer()
        transformed_df = transformer.transform(raw_df, filename)
        
        if transformed_df.empty:
            return jsonify({
                'status': 'error',
                'message': 'No valid transactions after transformation. Please check date and amount formats.'
            }), 400
        
        # Load
        file_type = filename.rsplit('.', 1)[1].upper()
        result = loader.load(transformed_df, filename, file_type)
        
        # Cleanup uploaded file
        try:
            os.remove(filepath)
        except:
            pass
        
        if result['status'] == 'Success':
            # Get sample data for display
            sample_data = transformed_df.head(10).to_dict('records')
            
            return jsonify({
                'status': 'success',
                'message': f'Successfully processed and loaded {result["rows_loaded"]} transactions!',
                'data': {
                    'rows_extracted': len(raw_df),
                    'rows_transformed': len(transformed_df),
                    'rows_loaded': result['rows_loaded'],
                    'run_id': result.get('run_id'),
                    'duration_seconds': result.get('duration_seconds', 0),
                    'sample_data': sample_data
                }
            })
        else:
            return jsonify({
                'status': 'error',
                'message': result.get('error_message', 'Unknown error during load')
            }), 500
            
    except Exception as e:
        error_message = str(e)
        error_traceback = traceback.format_exc()
        print(f"ETL Error: {error_traceback}")
        
        return jsonify({
            'status': 'error',
            'message': f'Error processing file: {error_message}'
        }), 500


@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    """Get transactions from database."""
    global loader
    
    if not loader:
        return jsonify({
            'status': 'error',
            'message': 'Database not connected'
        }), 400
    
    try:
        limit = request.args.get('limit', 100, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        transactions_df = loader.get_transactions(limit=limit)
        
        # Convert to dict for JSON response
        transactions = transactions_df.to_dict('records')
        
        return jsonify({
            'status': 'success',
            'data': transactions,
            'count': len(transactions)
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get summary statistics."""
    global loader
    
    if not loader:
        return jsonify({
            'status': 'error',
            'message': 'Database not connected'
        }), 400
    
    try:
        stats = loader.get_summary_stats()
        top_merchants = loader.get_top_merchants(limit=10)
        
        return jsonify({
            'status': 'success',
            'data': {
                'summary': stats,
                'top_merchants': top_merchants.to_dict('records') if not top_merchants.empty else []
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/etl-logs', methods=['GET'])
def get_etl_logs():
    """Get ETL run logs."""
    global db_connection
    
    if not db_connection:
        return jsonify({
            'status': 'error',
            'message': 'Database not connected'
        }), 400
    
    try:
        query = """
            SELECT TOP 50
                RunID,
                SourceFileName,
                FileType,
                RowsExtracted,
                RowsTransformed,
                RowsLoaded,
                StartTime,
                EndTime,
                DurationSeconds,
                Status,
                ErrorMessage
            FROM ETLRunLog
            ORDER BY StartTime DESC
        """
        
        logs = db_connection.execute_query(query)
        
        return jsonify({
            'status': 'success',
            'data': logs
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500




if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    print("Bank Statement ETL Application")
    print("Server: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)

