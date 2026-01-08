# Quick installation script for AI NLQ Interface module (Windows)

Write-Host "======================================" -ForegroundColor Cyan
Write-Host "AI NLQ Interface - Quick Install" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

# Check if Docker is running
Write-Host "1. Checking Docker status..." -ForegroundColor Yellow
$dockerRunning = docker ps 2>$null | Select-String "odoo_web"
if (-not $dockerRunning) {
    Write-Host "❌ Odoo container not running. Starting Docker..." -ForegroundColor Red
    docker-compose up -d
    Start-Sleep -Seconds 10
} else {
    Write-Host "✅ Odoo container is running" -ForegroundColor Green
}

# Install Python dependencies
Write-Host ""
Write-Host "2. Installing Python dependencies in Odoo container..." -ForegroundColor Yellow
docker exec odoo_web pip install --break-system-packages openai python-dotenv
Write-Host "✅ Dependencies installed" -ForegroundColor Green

# Restart Odoo
Write-Host ""
Write-Host "3. Restarting Odoo..." -ForegroundColor Yellow
docker-compose restart web
Start-Sleep -Seconds 5
Write-Host "✅ Odoo restarted" -ForegroundColor Green

Write-Host ""
Write-Host "======================================" -ForegroundColor Cyan
Write-Host "Installation Complete!" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Open Odoo: http://localhost:8069"
Write-Host "2. Enable Developer Mode (Settings → Activate Developer Mode)"
Write-Host "3. Go to Apps → Update Apps List"
Write-Host "4. Search for 'AI Natural Language Query Interface'"
Write-Host "5. Click Install"
Write-Host ""
Write-Host "Don't forget to configure Azure OpenAI credentials!" -ForegroundColor Yellow
Write-Host "See README.md for details."
