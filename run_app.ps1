# Start Bank Statement ETL Application
Write-Host "Starting Bank Statement ETL Application..." -ForegroundColor Green
Write-Host ""

# Change to script directory
Set-Location $PSScriptRoot

# Start Flask app
python app.py

