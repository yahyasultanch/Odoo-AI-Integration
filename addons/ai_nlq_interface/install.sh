#!/bin/bash
# Quick installation script for AI NLQ Interface module

echo "======================================"
echo "AI NLQ Interface - Quick Install"
echo "======================================"
echo ""

# Check if Docker is running
echo "1. Checking Docker status..."
if ! docker ps | grep -q odoo_web; then
    echo "❌ Odoo container not running. Starting Docker..."
    docker-compose up -d
    sleep 10
else
    echo "✅ Odoo container is running"
fi

# Install Python dependencies
echo ""
echo "2. Installing Python dependencies in Odoo container..."
docker exec -it odoo_web pip install openai python-dotenv
echo "✅ Dependencies installed"

# Restart Odoo
echo ""
echo "3. Restarting Odoo..."
docker-compose restart web
sleep 5
echo "✅ Odoo restarted"

echo ""
echo "======================================"
echo "Installation Complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo "1. Open Odoo: http://localhost:8069"
echo "2. Enable Developer Mode (Settings → Activate Developer Mode)"
echo "3. Go to Apps → Update Apps List"
echo "4. Search for 'AI Natural Language Query Interface'"
echo "5. Click Install"
echo ""
echo "Don't forget to configure Azure OpenAI credentials!"
echo "See README.md for details."
