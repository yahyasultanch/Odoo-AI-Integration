# Odoo AI Integration Project

## Project Structure

```
Odoo-Integration/
├── src/
│   ├── agents/           # AI agents (Order Booker, NLQ Interface)
│   ├── services/         # Core services (Odoo client, AI service)
│   └── api/             # FastAPI application
├── tests/               # Test files
├── config/              # Odoo configuration files
├── addons/              # Custom Odoo modules
├── .env                 # Environment variables
├── requirements.txt     # Python dependencies
└── docker-compose.yml   # Docker configuration
```

## Quick Start

1. Start Odoo: `docker-compose up -d`
2. Install dependencies: `pip install -r requirements.txt`
3. Configure `.env` file with your credentials
4. Run tests: `python tests/test_azure_openai.py`
