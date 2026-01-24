# Odoo AI Integration System

A comprehensive AI-powered automation system for Odoo 18.0 that provides natural language querying capabilities and automated email-to-order processing.

## Overview

This project integrates artificial intelligence into Odoo ERP to streamline business operations through two primary features:

1. **AI Natural Language Query Interface** - Query and manage Odoo data using plain English
2. **Automated Email Order Processing** - Automatically converts customer order emails into Odoo sales orders

## Key Features

### Natural Language Query Interface
- Query any Odoo model (customers, products, orders, invoices) using natural language
- Create records (customers, sales orders) via natural language commands
- Intelligent model detection and field mapping
- Fuzzy matching for company names, products, and search terms
- Comprehensive audit logging for compliance and debugging
- Admin-level access controls

### Email Order Processing
- Monitors email inbox for customer order requests
- AI-powered extraction of customer information and order details
- Automatic product matching with typo correction
- Customer lookup or creation with complete contact details
- Policy validation and business rule enforcement
- Draft sales order generation for review and approval

## Technology Stack

### Core Technologies
- **Odoo 18.0** - ERP platform
- **Python 3.12+** - Backend programming language
- **PostgreSQL 15** - Database
- **Docker & Docker Compose** - Containerization

### AI Integration
- **Azure OpenAI** - Cloud AI service (gpt-4o-mini)
- **Ollama** - Local AI alternative (llama3:latest)

### Python Libraries
- `openai` - Azure OpenAI SDK
- `requests` - HTTP client for Ollama
- `python-dotenv` - Environment variable management
- `imaplib` - Email monitoring (built-in)
- Standard library: `xmlrpc.client`, `json`, `re`

## Project Structure

```
Odoo-AI-integration/
├── addons/                         # Odoo custom modules
│   ├── ai_nlq_interface/           # Natural language query module
│   │   ├── models/
│   │   │   ├── nlq_processor.py    # Core NLQ processing engine
│   │   │   ├── nlq_query.py        # Query history model
│   │   │   └── policy_guardrails.py # Business rule validation
│   │   ├── views/
│   │   │   ├── dashboard_views.xml # AI Assistant interface
│   │   │   └── nlq_query_views.xml # Query history views
│   │   ├── security/
│   │   │   ├── security.xml        # Access control rules
│   │   │   └── ir.model.access.csv # Model permissions
│   │   └── __manifest__.py         # Module metadata
│   └── ai_audit_log/               # Audit logging module
│       ├── models/
│       │   └── audit_log.py        # Audit trail storage
│       └── views/
│           └── audit_log_views.xml # Audit log interface
├── src/                            # Python services
│   ├── agents/
│   │   └── order_booker_agent.py   # Email order processing agent
│   ├── services/
│   │   ├── ai_service.py           # Azure OpenAI wrapper
│   │   ├── email_monitor.py        # IMAP email monitoring
│   │   ├── odoo_client.py          # Odoo XML-RPC client
│   │   └── policy_validator.py     # Order validation rules
│   └── order_email_processor.py    # Email processor entry point
├── config/
│   └── odoo.conf                   # Odoo configuration
├── tests/                          # Test scripts
│   ├── test_azure_openai.py
│   ├── test_odoo_api.py
│   └── test_email_connection.py
├── docker-compose.yml              # Container orchestration
├── requirements.txt                # Python dependencies
├── .env                            # Environment variables (not tracked)
└── .env.example                    # Environment template
```

## Installation

### Prerequisites
- Docker Desktop 4.x
- Git
- Python 3.12+
- Gmail account with App Password (for email integration)
- Azure OpenAI resource (or Ollama for local AI)

### Quick Start

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Odoo-AI-integration
   ```

2. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

3. **Start Docker containers**
   ```bash
   docker-compose up -d
   ```

4. **Initialize Odoo database**
   - Open http://localhost:8069
   - Create database: `ai_integration`
   - Install required apps: Sales, Contacts

5. **Install AI modules**
   - Go to Apps menu
   - Update Apps List
   - Install "AI Natural Language Query Interface"
   - Install "AI Audit Log"

6. **Set up Python environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   pip install -r requirements.txt
   ```

For detailed installation instructions, see the Installation Manual.

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# AI Provider Selection
AI_PROVIDER=azure              # Options: azure, ollama

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-resource.cognitiveservices.azure.com/
AZURE_OPENAI_KEY=your-api-key
AZURE_OPENAI_DEPLOYMENT=gpt-4o-mini
AZURE_OPENAI_API_VERSION=2024-12-01-preview

# Ollama Configuration (if using local AI)
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=llama3:latest

# Odoo Configuration
ODOO_URL=http://localhost:8069
ODOO_DB=ai_integration
ODOO_USERNAME=your-email@gmail.com
ODOO_PASSWORD=admin

# Email Configuration
EMAIL_ADDRESS=your-email@gmail.com
EMAIL_PASSWORD=your-gmail-app-password
EMAIL_IMAP_SERVER=imap.gmail.com
EMAIL_CHECK_INTERVAL=60
```

### Docker Configuration

The `docker-compose.yml` file defines two services:

- **web** - Odoo 18.0 application server (port 8069)
- **db** - PostgreSQL 15 database (port 5432)

AI environment variables are passed to the Odoo container for use by the NLQ module.

## Usage

### Starting the Email Order Processor

```bash
# Activate virtual environment
.venv\Scripts\activate

# Run the email processor
python src/services/order_email_processor.py
```

The processor monitors your inbox every 60 seconds and automatically creates draft sales orders from customer emails.

### Using the AI Natural Language Query Interface

1. Open Odoo web interface: http://localhost:8069
2. Navigate to **AI Assistant** from the main menu
3. Type your query or command in the text box
4. Click **Process Query**
5. Review results in the table view

#### Query Examples

**Read Operations:**
```
Show all customers from Germany
List products with price above 200 euros
Find orders for Antwerp Logistics
Show top 10 overdue invoices
List all quotations sent this week
```

**Write Operations:**
```
Create customer John Smith with email john@company.com
Create sales order for sarah@example.com: 10x Office Chair Black
Make contact Pierre Dubois, CEO of Tech Corp, email pierre@techcorp.fr
```

### Email Order Format

Send emails to your configured inbox with this structure:

The system will:
1. Extract customer information (prioritizes signature email)
2. Match products to your catalog (handles typos)
3. Find or create customer record
4. Create draft sales order
5. Mark email as read

## Architecture

### System Components

**Frontend:**
- Odoo 18.0 web interface
- Custom AI Assistant module with wizard interface
- Query history and audit log views

**Backend:**
- Python services for email processing and AI integration
- Odoo TransientModel for NLQ processing
- XML-RPC client for Odoo API communication

**AI Layer:**
- Azure OpenAI or Ollama for natural language understanding
- Prompt engineering for accurate extraction and query generation
- JSON response parsing with error handling

**Data Layer:**
- PostgreSQL database for Odoo data
- Docker volumes for data persistence
- Audit log for compliance tracking

### Data Flow

**Email Order Processing:**
```
Email Inbox → Email Monitor → AI Service → Order Booker Agent → Odoo API → Sales Order
```

**Natural Language Query:**
```
User Input → NLQ Processor → AI Service → Query Execution → Odoo ORM → Results Display
```

## Odoo Modules

### AI Natural Language Query Interface (ai_nlq_interface)

**Version:** 1.0.0  
**Category:** Administration  
**Dependencies:** base, sale

**Key Models:**
- `nlq.query` - Query history and tracking
- `nlq.processor` - Core NLQ processing engine
- `nlq.policy.guardrails` - Business rule validation

**Features:**
- Natural language to Odoo domain conversion
- Multi-model support (res.partner, product.product, sale.order, account.move)
- Read and write operations
- Fuzzy matching for improved search
- Comprehensive error handling

### AI Audit Log (ai_audit_log)

**Version:** 1.0  
**Category:** Tools  
**Dependencies:** base, sale, ai_nlq_interface

**Key Model:**
- `ai.audit.log` - Comprehensive audit trail

**Captured Data:**
- User prompt and AI interpretation
- Action type (search, create, update, delete)
- Model and record IDs affected
- Before/after values for modifications
- Execution time and status
- Timestamp and user information

## Testing

### Available Test Scripts

```bash
# Test Azure OpenAI connection
python tests/test_azure_openai.py

# Test Odoo API connectivity
python tests/test_odoo_api.py

# Test email connection
python tests/test_email_connection.py
```

### Manual Testing

**Email Processing:**
1. Start email processor
2. Send test email with product names
3. Check terminal for processing logs
4. Verify draft order in Odoo

**NLQ Interface:**
1. Open AI Assistant in Odoo
2. Run sample queries
3. Verify results match expectations
4. Check audit logs for query details

## AI Provider Options

### Azure OpenAI (Cloud)

**Advantages:**
- Enterprise-grade reliability
- Fast response times
- Managed service
- Pay-per-use pricing

**Setup:**
1. Create Azure OpenAI resource
2. Deploy gpt-4o-mini model
3. Copy endpoint and key to `.env`

### Ollama (Local)

**Advantages:**
- Cost-effective (free)
- Data privacy (local processing)
- No API rate limits
- Offline capability

**Setup:**
1. Install Ollama from https://ollama.ai
2. Pull model: `ollama pull llama3:latest`
3. Set AI_PROVIDER=ollama in `.env`

## Security Considerations

### Access Control
- AI Assistant module restricted to administrators
- All operations logged in audit trail
- User permissions enforced at model level

### Data Protection
- Email credentials stored in environment variables
- API keys not committed to repository
- Docker secrets for production deployment

### Audit Trail
- Every AI operation logged with full context
- Before/after values for data modifications
- User identification and timestamps
- Compliance reporting capabilities

## Performance

### Metrics

- Email processing: ~2 minutes per email
- NLQ query: ~2-4 seconds response time
- Database queries: Optimized with proper indexing
- Concurrent users: Supports multiple simultaneous queries

### Optimization Tips

- Use specific queries instead of broad searches
- Limit result sets with quantity constraints
- Regular database maintenance
- Monitor Docker resource usage

## Support

For issues and questions:
- Review the User Manual for usage instructions
- Check the Installation Manual for setup guidance
- Review audit logs for error diagnostics
- Check Docker logs for container issues

## Acknowledgments

- Odoo Community for ERP platform
- OpenAI for AI capabilities
- Docker for containerization
- PostgreSQL for database reliability

---