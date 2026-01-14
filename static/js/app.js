// Bank Statement ETL System - JavaScript

// Database Connection
document.getElementById('db-connection-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const formData = {
        server: document.getElementById('db-server').value,
        database: document.getElementById('db-database').value,
        use_windows_auth: document.getElementById('use-windows-auth').checked,
        username: document.getElementById('db-username').value,
        password: document.getElementById('db-password').value
    };
    
    const statusDiv = document.getElementById('db-status');
    statusDiv.className = 'status-message info';
    statusDiv.textContent = 'Connecting...';
    statusDiv.style.display = 'block';
    
    try {
        const response = await fetch('/api/connect-db', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(formData)
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
            statusDiv.className = 'status-message success';
            statusDiv.textContent = data.message;
            
            // Load initial data
            loadTransactions();
            loadStats();
            loadETLLogs();
        } else {
            statusDiv.className = 'status-message error';
            statusDiv.textContent = data.message;
        }
    } catch (error) {
        statusDiv.className = 'status-message error';
        statusDiv.textContent = 'Connection error: ' + error.message;
    }
});

// Toggle SQL Auth fields
document.getElementById('use-windows-auth').addEventListener('change', (e) => {
    const sqlAuthFields = document.getElementById('sql-auth-fields');
    sqlAuthFields.style.display = e.target.checked ? 'none' : 'block';
});

// File Upload and ETL Processing
document.getElementById('upload-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const fileInput = document.getElementById('file-input');
    const bankFormat = document.getElementById('bank-format').value;
    const processBtn = document.getElementById('process-btn');
    const statusDiv = document.getElementById('upload-status');
    const progressSection = document.getElementById('progress-section');
    const resultsSection = document.getElementById('results-section');
    const progressFill = document.getElementById('progress-fill');
    const progressText = document.getElementById('progress-text');
    
    if (!fileInput.files[0]) {
        statusDiv.className = 'status-message error';
        statusDiv.textContent = 'Please select a file';
        statusDiv.style.display = 'block';
        return;
    }
    
    // Show progress
    progressSection.style.display = 'block';
    resultsSection.style.display = 'none';
    processBtn.disabled = true;
    statusDiv.style.display = 'none';
    
    // Reset progress
    progressFill.style.width = '0%';
    progressText.textContent = 'Uploading file...';
    
    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    formData.append('bank_format', bankFormat);
    
    try {
        // Update progress
        progressFill.style.width = '20%';
        progressText.textContent = 'Extracting data...';
        
        const response = await fetch('/api/process-etl', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
            // Show success
            progressFill.style.width = '100%';
            progressText.textContent = 'Complete!';
            
            statusDiv.className = 'status-message success';
            statusDiv.textContent = data.message;
            statusDiv.style.display = 'block';
            
            // Show results
            displayResults(data.data);
            resultsSection.style.display = 'block';
            
            // Reload data
            loadTransactions();
            loadStats();
            loadETLLogs();
            
            // Reset form
            fileInput.value = '';
        } else {
            progressFill.style.width = '0%';
            progressText.textContent = 'Error';
            
            statusDiv.className = 'status-message error';
            statusDiv.textContent = data.message;
            statusDiv.style.display = 'block';
        }
    } catch (error) {
        progressFill.style.width = '0%';
        progressText.textContent = 'Error';
        
        statusDiv.className = 'status-message error';
        statusDiv.textContent = 'Error: ' + error.message;
        statusDiv.style.display = 'block';
    } finally {
        processBtn.disabled = false;
    }
});

// Display Results
function displayResults(data) {
    const resultsContent = document.getElementById('results-content');
    
    let html = `
        <div class="result-summary">
            <div class="result-item">
                <label>Rows Extracted</label>
                <value>${data.rows_extracted}</value>
            </div>
            <div class="result-item">
                <label>Rows Transformed</label>
                <value>${data.rows_transformed}</value>
            </div>
            <div class="result-item">
                <label>Rows Loaded</label>
                <value>${data.rows_loaded}</value>
            </div>
            <div class="result-item">
                <label>Duration</label>
                <value>${data.duration_seconds.toFixed(2)}s</value>
            </div>
        </div>
    `;
    
    if (data.sample_data && data.sample_data.length > 0) {
        html += '<h3>Sample Data:</h3>';
        html += '<table><thead><tr><th>Date</th><th>Amount</th><th>Description</th><th>Type</th><th>Merchant</th></tr></thead><tbody>';
        
        data.sample_data.forEach(row => {
            const date = new Date(row.TxnDateTime).toLocaleDateString();
            const amount = parseFloat(row.Amount).toFixed(2);
            const type = row.IsCredit ? 'Credit' : 'Debit';
            const merchant = row.MerchantName || 'N/A';
            
            html += `
                <tr>
                    <td>${date}</td>
                    <td>$${amount}</td>
                    <td>${row.Description}</td>
                    <td>${type}</td>
                    <td>${merchant}</td>
                </tr>
            `;
        });
        
        html += '</tbody></table>';
    }
    
    resultsContent.innerHTML = html;
}

// Load Transactions
async function loadTransactions() {
    const tableDiv = document.getElementById('transactions-table');
    tableDiv.innerHTML = '<div class="loading">Loading transactions</div>';
    
    try {
        const response = await fetch('/api/transactions?limit=50');
        const data = await response.json();
        
        if (data.status === 'success' && data.data.length > 0) {
            let html = '<table><thead><tr><th>Date</th><th>Amount</th><th>Description</th><th>Type</th><th>Merchant</th></tr></thead><tbody>';
            
            data.data.forEach(row => {
                const date = new Date(row.TxnDateTime).toLocaleDateString();
                const amount = parseFloat(row.Amount).toFixed(2);
                const type = row.IsCredit ? 'Credit' : 'Debit';
                const merchant = row.MerchantName || 'N/A';
                
                html += `
                    <tr>
                        <td>${date}</td>
                        <td>$${amount}</td>
                        <td>${row.Description}</td>
                        <td>${type}</td>
                        <td>${merchant}</td>
                    </tr>
                `;
            });
            
            html += '</tbody></table>';
            tableDiv.innerHTML = html;
        } else {
            tableDiv.innerHTML = '<p>No transactions found. Upload a bank statement to get started.</p>';
        }
    } catch (error) {
        tableDiv.innerHTML = '<p class="error">Error loading transactions: ' + error.message + '</p>';
    }
}

// Load Statistics
async function loadStats() {
    const statsContent = document.getElementById('stats-content');
    statsContent.innerHTML = '<div class="loading">Loading statistics</div>';
    
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        if (data.status === 'success') {
            const summary = data.data.summary;
            const topMerchants = data.data.top_merchants;
            
            let html = '<div class="stats-grid">';
            html += `
                <div class="stat-card">
                    <h3>Total Credits</h3>
                    <div class="value">$${parseFloat(summary.TotalCredits || 0).toFixed(2)}</div>
                </div>
                <div class="stat-card">
                    <h3>Total Debits</h3>
                    <div class="value">$${parseFloat(summary.TotalDebits || 0).toFixed(2)}</div>
                </div>
                <div class="stat-card">
                    <h3>Net Amount</h3>
                    <div class="value">$${parseFloat(summary.NetAmount || 0).toFixed(2)}</div>
                </div>
                <div class="stat-card">
                    <h3>Total Transactions</h3>
                    <div class="value">${summary.TotalTransactions || 0}</div>
                </div>
            `;
            html += '</div>';
            
            if (topMerchants.length > 0) {
                html += '<h3 style="margin-top: 20px;">Top Merchants:</h3>';
                html += '<table><thead><tr><th>Merchant</th><th>Transactions</th><th>Total Amount</th></tr></thead><tbody>';
                
                topMerchants.forEach(merchant => {
                    const total = parseFloat(merchant.TotalCredits || 0) + parseFloat(merchant.TotalDebits || 0);
                    html += `
                        <tr>
                            <td>${merchant.MerchantName}</td>
                            <td>${merchant.TransactionCount}</td>
                            <td>$${total.toFixed(2)}</td>
                        </tr>
                    `;
                });
                
                html += '</tbody></table>';
            }
            
            statsContent.innerHTML = html;
        } else {
            statsContent.innerHTML = '<p>Error loading statistics: ' + data.message + '</p>';
        }
    } catch (error) {
        statsContent.innerHTML = '<p class="error">Error loading statistics: ' + error.message + '</p>';
    }
}

// Load ETL Logs
async function loadETLLogs() {
    const logsTable = document.getElementById('logs-table');
    logsTable.innerHTML = '<div class="loading">Loading ETL logs</div>';
    
    try {
        const response = await fetch('/api/etl-logs');
        const data = await response.json();
        
        if (data.status === 'success' && data.data.length > 0) {
            let html = '<table><thead><tr><th>Run ID</th><th>File Name</th><th>Type</th><th>Rows Loaded</th><th>Status</th><th>Start Time</th><th>Duration</th></tr></thead><tbody>';
            
            data.data.forEach(log => {
                const startTime = new Date(log.StartTime).toLocaleString();
                const duration = log.DurationSeconds ? log.DurationSeconds + 's' : 'N/A';
                const statusClass = log.Status === 'Success' ? 'success' : 'error';
                
                html += `
                    <tr>
                        <td>${log.RunID}</td>
                        <td>${log.SourceFileName}</td>
                        <td>${log.FileType}</td>
                        <td>${log.RowsLoaded}</td>
                        <td><span class="status-${statusClass}">${log.Status}</span></td>
                        <td>${startTime}</td>
                        <td>${duration}</td>
                    </tr>
                `;
            });
            
            html += '</tbody></table>';
            logsTable.innerHTML = html;
        } else {
            logsTable.innerHTML = '<p>No ETL logs found.</p>';
        }
    } catch (error) {
        logsTable.innerHTML = '<p class="error">Error loading ETL logs: ' + error.message + '</p>';
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    console.log('Bank Statement ETL System loaded');
});

