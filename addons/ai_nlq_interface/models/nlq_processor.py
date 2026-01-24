# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import json
import os
import time
import logging

_logger = logging.getLogger(__name__)

try:
    from openai import AzureOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    _logger.warning("OpenAI library not available. Install with: pip install openai")
    OPENAI_AVAILABLE = False


class NLQProcessor(models.TransientModel):
    """Transient model for processing Natural Language Queries"""
    _name = 'ai.nlq.processor'
    _description = 'AI NLQ Processor'
    
    query_text = fields.Text(
        string='Your Query',
        required=True,
        placeholder='e.g., "Show top 10 overdue invoices" or "Create sales order for John Smith with 2x Cabinet at $140"'
    )
    
    result_text = fields.Text(
        string='Result',
        readonly=True
    )
    
    result_html = fields.Html(
        string='Formatted Result',
        readonly=True
    )
    
    def _get_ai_client(self):
        """Initialize Azure OpenAI client"""
        if not OPENAI_AVAILABLE:
            raise UserError(_("OpenAI library is not installed. Please install it first."))
        
        # Get Azure OpenAI credentials from environment or system parameters
        api_key = os.getenv("AZURE_OPENAI_KEY") or self.env['ir.config_parameter'].sudo().get_param('azure_openai.api_key')
        api_version = os.getenv("AZURE_OPENAI_API_VERSION") or self.env['ir.config_parameter'].sudo().get_param('azure_openai.api_version')
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT") or self.env['ir.config_parameter'].sudo().get_param('azure_openai.endpoint')
        deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT") or self.env['ir.config_parameter'].sudo().get_param('azure_openai.deployment')
        
        if not all([api_key, api_version, endpoint, deployment]):
            raise UserError(_("Azure OpenAI credentials are not configured. Please set them in system parameters or environment variables."))
        
        client = AzureOpenAI(
            api_key=api_key,
            api_version=api_version,
            azure_endpoint=endpoint
        )
        
        return client, deployment
    
    def _analyze_query(self, query_text):
        """
        Use AI to analyze the query and determine intent and parameters
        
        Returns:
            {
                "query_type": "read" or "write",
                "intent": "description of what user wants",
                "action": "search", "create", "update", etc.,
                "model": "sale.order", "account.move", etc.,
                "domain": [...] for search operations,
                "values": {...} for create operations,
                "limit": 10,
                "fields": ["name", "amount_total", ...]
            }
        """
        client, deployment = self._get_ai_client()
        
        system_prompt = """You are an Odoo ERP assistant. Analyze user queries and convert them to Odoo operations.
CRITICAL: Return ONLY valid JSON. No explanations, no comments, no markdown - just pure JSON.

AVAILABLE MODELS:
- sale.order: Sales Orders (fields: name, partner_id, amount_total, state, date_order, order_line)
- account.move: Invoices (fields: name, partner_id, amount_total, state, invoice_date, payment_state)
- res.partner: Customers/Contacts (fields: name, email, phone, company_type)
- product.template: Products (fields: name, list_price, type, categ_id, default_code)
- stock.picking: Deliveries (fields: name, partner_id, state, scheduled_date)

QUERY TYPES:
1. READ: Show/List/Find/Get data (use search_read)
2. WRITE: Create/Make/Add records (use create)
3. UPDATE: Edit/Update/Modify existing records (use update)

Return JSON with this structure:
{
    "query_type": "read" or "write",
    "intent": "brief description",
    "action": "search_read" or "create",
    "model": "odoo.model.name",
    "domain": [[field, operator, value]] for searches,
    "values": {field: value} for creates,
    "fields": ["field1", "field2"] for searches,
    "limit": number,
    "order": "field desc"
}

EXAMPLES:

Query: "Show top 10 overdue invoices"
Response:
{
    "query_type": "read",
    "intent": "Show overdue invoices",
    "action": "search_read",
    "model": "account.move",
    "domain": [["move_type", "=", "out_invoice"], ["payment_state", "in", ["not_paid", "partial"]], ["state", "=", "posted"]],
    "fields": ["name", "partner_id", "amount_total", "invoice_date", "payment_state"],
    "limit": 10,
    "order": "invoice_date asc"
}

Query: "List all customers from Germany"
Response:
{
    "query_type": "read",
    "intent": "List customers from Germany",
    "action": "search_read",
    "model": "res.partner",
    "domain": [["country_id.name", "=", "Germany"]],
    "fields": ["name", "email", "phone", "country_id"],
    "limit": null,
    "order": "name asc"
}

CRITICAL: For country filtering, ALWAYS use "country_id.name" NOT "country". Example: [["country_id.name", "=", "Germany"]]

Query: "Show customers from France with email"
Response:
{
    "query_type": "read",
    "intent": "Show French customers with email",
    "action": "search_read",
    "model": "res.partner",
    "domain": [["country_id.name", "=", "France"], ["email", "!=", false]],
    "fields": ["name", "email", "phone", "country_id"],
    "limit": null,
    "order": "name asc"
}

Query: "List all unpaid sales orders of Gemini Furnitures"
Response:
{
    "query_type": "read",
    "intent": "List unpaid orders for specific customer",
    "action": "search_read",
    "model": "sale.order",
    "domain": [["partner_id.name", "ilike", "Gemini"], ["invoice_status", "=", "to invoice"]],
    "fields": ["name", "partner_id", "amount_total", "date_order", "state"],
    "limit": null,
    "order": "date_order desc"
}

CRITICAL: For partner/customer filtering in sales orders, ALWAYS use "partner_id.name" NOT "partner_name". Example: [["partner_id.name", "=", "Customer Name"]]

Query: "Show all sales orders for Azure Interior"
Response:
{
    "query_type": "read",
    "intent": "Show sales orders for specific customer",
    "action": "search_read",
    "model": "sale.order",
    "domain": [["partner_id.name", "ilike", "Azure Interior"]],
    "fields": ["name", "partner_id", "amount_total", "date_order", "state"],
    "limit": null,
    "order": "date_order desc"
}

Query: "Show all quotations for Antwerp Logistics"
Response:
{
    "query_type": "read",
    "intent": "Show quotations for company",
    "action": "search_read",
    "model": "sale.order",
    "domain": [["partner_id.name", "ilike", "Antwerp"], ["state", "in", ["draft", "sent"]]],
    "fields": ["name", "partner_id", "amount_total", "date_order", "state"],
    "limit": null,
    "order": "date_order desc"
}

CRITICAL: For partner/customer name filtering, ALWAYS use "ilike" operator for partial matching. This allows "Antwerp Logistics" to match "Antwerp Logistics BVBA" or "Antwerp Logistics Inc".

Query: "Create sales order for John Smith with 5x Cabinet at $140"
Response:
{
    "query_type": "write",
    "intent": "Create sales order for John Smith",
    "action": "create",
    "model": "sale.order",
    "values": {
        "partner_name": "John Smith",
        "order_lines": [
            {"product_name": "Cabinet", "quantity": 5, "price": 140.0}
        ]
    }
}

Query: "Create sales order for John Smith of 5x Acoustic Bloc Screens"
Response:
{
    "query_type": "write",
    "intent": "Create sales order",
    "action": "create",
    "model": "sale.order",
    "values": {
        "partner_name": "John Smith",
        "order_lines": [
            {"product_name": "Acoustic Bloc Screens", "quantity": 5}
        ]
    }
}

Query: "Create sales order for Marie Dubois from France with 3x Cabinet"
Response:
{
    "query_type": "write",
    "intent": "Create sales order",
    "action": "create",
    "model": "sale.order",
    "values": {
        "partner_name": "Marie Dubois",
        "country": "France",
        "order_lines": [
            {"product_name": "Cabinet", "quantity": 3}
        ]
    }
}

Query: "Make customer named Tech Corp with email tech@example.com"
Response:
{
    "query_type": "write",
    "intent": "Create customer",
    "action": "create",
    "model": "res.partner",
    "values": {
        "name": "Tech Corp",
        "email": "tech@example.com"
    }
}

Query: "Create a contact named Sarah Markins with email sarah@gmail.com. She is from France."
Response:
{
    "query_type": "write",
    "intent": "Create contact from France",
    "action": "create",
    "model": "res.partner",
    "values": {
        "name": "Sarah Markins",
        "email": "sarah@gmail.com",
        "country": "France"
    }
}

Query: "Make contact Pierre Dubois, CEO of Tech Solutions France, email pierre@techsol.fr, phone +33123456789, address 45 Rue de Paris, Lyon 69001, France, VAT FR12345678"
Response:
{
    "query_type": "write",
    "intent": "Create comprehensive contact",
    "action": "create",
    "model": "res.partner",
    "values": {
        "name": "Pierre Dubois",
        "email": "pierre@techsol.fr",
        "company": "Tech Solutions France",
        "job_position": "CEO",
        "phone": "+33123456789",
        "street": "45 Rue de Paris",
        "city": "Lyon",
        "zip": "69001",
        "country": "France",
        "vat": "FR12345678"
    }
}

Query: "Create a new product called Premium Office Chair with price 450 euros"
Response:
{
    "query_type": "write",
    "intent": "Create product",
    "action": "create",
    "model": "product.template",
    "values": {
        "name": "Premium Office Chair",
        "list_price": 450.0,
        "type": "consu"
    }
}

Query: "Add a product named Wireless Mouse priced at 25.50"
Response:
{
    "query_type": "write",
    "intent": "Create product",
    "action": "create",
    "model": "product.template",
    "values": {
        "name": "Wireless Mouse",
        "list_price": 25.5
    }
}

Query: "Update the price of Cabinet with Doors to 160 euros"
Response:
{
    "query_type": "write",
    "intent": "Update product price",
    "action": "update",
    "model": "product.template",
    "product_name": "Cabinet with Doors",
    "values": {
        "list_price": 160.0
    }
}

Query: "Change the price of Acoustic Bloc Screens to 320"
Response:
{
    "query_type": "write",
    "intent": "Update product price",
    "action": "update",
    "model": "product.template",
    "product_name": "Acoustic Bloc Screens",
    "values": {
        "list_price": 320.0
    }
}

CRITICAL RULES FOR SALES ORDER CREATION:
- Use "partner_name" NOT "partner_id" - this is the customer's name as text
- Use "order_lines" (plural) NOT "order_line"
- Inside order_lines, use "product_name" NOT "product_id" - this is the product name as text
- Extract "country" if mentioned (e.g., "from Netherlands", "in France") - defaults to Belgium if not specified
- Country affects tax: Belgium = 21% VAT, other countries = 0% (export)
- ALWAYS extract customer name into "partner_name" 
- ALWAYS extract products into "order_lines" array with "product_name", "quantity", and optionally "price"

Be precise with Odoo field names and operators. Use proper domain syntax."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Analyze this query: {query_text}"}
        ]
        
        response = client.chat.completions.create(
            model=deployment,
            messages=messages,
            temperature=0.3,
            max_tokens=1000,
            response_format={"type": "json_object"}
        )
        
        result = response.choices[0].message.content.strip()
        
        # Log the raw AI response for debugging
        _logger.info("="*60)
        _logger.info("AI RAW RESPONSE:")
        _logger.info(result)
        _logger.info("="*60)
        
        # Parse JSON from response - with better cleaning
        if result.startswith("```json"):
            result = result[7:]
        if result.startswith("```"):
            result = result[3:]
        if result.endswith("```"):
            result = result[:-3]
        
        # Remove any trailing commas before closing braces/brackets
        result = result.strip()
        
        try:
            parsed = json.loads(result)
            _logger.info("PARSED JSON:")
            _logger.info(json.dumps(parsed, indent=2))
            return parsed
        except json.JSONDecodeError as e:
            raise ValueError(f"AI returned invalid JSON: {str(e)}. Response was: {result[:200]}")
    
    def _execute_read_query(self, analysis):
        """Execute a read/search query"""
        model = analysis.get('model')
        domain = analysis.get('domain', [])
        fields = analysis.get('fields', [])
        limit = analysis.get('limit', 20)
        order = analysis.get('order', 'id desc')
        
        # Execute search_read
        records = self.env[model].search_read(
            domain=domain,
            fields=fields,
            limit=limit,
            order=order
        )
        
        return records
    
    def _execute_write_query(self, analysis):
        """Execute a write/create/update query - returns (record, action)"""
        model = analysis.get('model')
        action = analysis.get('action')
        values = analysis.get('values', {})
        
        if action == 'update':
            # Handle update operations
            if model == 'product.template':
                return self._update_product(analysis), action
            else:
                raise UserError(_("Updating records for model %s is not yet supported.") % model)
        
        # Handle create operations
        if model == 'sale.order':
            return self._create_sale_order(values), action
        elif model == 'account.move':
            return self._create_invoice(values), action
        elif model == 'res.partner':
            return self._create_partner(values), action
        elif model == 'product.template':
            return self._create_product(values), action
        else:
            raise UserError(_("Creating records for model %s is not yet supported.") % model)
    
    def _create_sale_order(self, values):
        """Create a sales order from natural language values"""
        _logger.info("="*60)
        _logger.info("CREATE SALES ORDER - VALUES RECEIVED:")
        _logger.info(json.dumps(values, indent=2))
        _logger.info("="*60)
        
        # Find or create customer
        partner_name = values.get('partner_name')
        partner_email = values.get('partner_email')
        partner_country = values.get('country')
        
        _logger.info(f"Looking for customer: name='{partner_name}', email='{partner_email}', country='{partner_country}'")
        
        partner = None
        if partner_email:
            partner = self.env['res.partner'].search([('email', '=', partner_email)], limit=1)
        if not partner and partner_name:
            partner = self.env['res.partner'].search([('name', 'ilike', partner_name)], limit=1)
        
        if not partner:
            # Create new customer with country
            country_name = partner_country or "Belgium"
            country = self.env['res.country'].search([('name', 'ilike', country_name)], limit=1)
            
            if not country:
                # Default to Belgium
                country = self.env['res.country'].search([('code', '=', 'BE')], limit=1)
            
            partner_vals = {
                'name': partner_name or 'Unknown Customer',
            }
            if partner_email:
                partner_vals['email'] = partner_email
            if country:
                partner_vals['country_id'] = country.id
            
            partner = self.env['res.partner'].create(partner_vals)
            _logger.info(f"Created new customer ID: {partner.id} with country: {country.name if country else 'None'}")
        
        # Determine tax based on customer's country
        tax_id = None
        if partner.country_id:
            # Get current user's company
            company_id = self.env.user.company_id.id
            
            if partner.country_id.code == 'BE':
                # Belgium 21% VAT
                tax = self.env['account.tax'].search([
                    ('amount', '=', 21),
                    ('type_tax_use', '=', 'sale'),
                    ('active', '=', True),
                    ('company_id', '=', company_id)
                ], limit=1)
            else:
                # Other countries - 0% (export)
                tax = self.env['account.tax'].search([
                    ('amount', '=', 0),
                    ('type_tax_use', '=', 'sale'),
                    ('active', '=', True),
                    ('company_id', '=', company_id)
                ], limit=1)
            
            if tax:
                tax_id = tax.id
                _logger.info(f"Using tax: {tax.name} ({tax.amount}%)")
        
        if not partner:
            raise UserError(_("Customer '%s' not found. Please create the customer first.") % (partner_name or partner_email))
        
        # Process order lines
        order_lines = []
        line_data_list = values.get('order_lines', [])
        
        if not line_data_list:
            raise UserError(_("No order lines provided. Please specify products and quantities."))
        
        for line_data in line_data_list:
            product_name = line_data.get('product_name')
            quantity = line_data.get('quantity', 1)
            price = line_data.get('price')
            
            if not product_name:
                continue
                
            # Find product - first search template, then get variant (same as Order Booker Agent)
            product_template = self.env['product.template'].search([
                ('name', 'ilike', product_name)
            ], limit=1)
            
            if not product_template:
                raise UserError(_("Product '%s' not found in Odoo. Available products can be viewed in Products menu.") % product_name)
            
            # Get product.product variant for this template
            product = self.env['product.product'].search([
                ('product_tmpl_id', '=', product_template.id)
            ], limit=1)
            
            if not product:
                raise UserError(_("Product variant for '%s' not found.") % product_name)
            
            # Always use Odoo's configured pricing
            line_vals = {
                'product_id': product.id,
                'product_uom_qty': quantity,
                'price_unit': product.list_price,
            }
            
            # Add tax if available
            if tax_id:
                line_vals['tax_id'] = [(6, 0, [tax_id])]  # Odoo many2many format
            
            order_lines.append((0, 0, line_vals))
        
        if not order_lines:
            raise UserError(_("No valid products found for the order."))
        
        # POLICY & GUARDRAILS VALIDATION
        order_values_for_validation = {
            'partner_id': partner.id,
            'order_line': order_lines,
        }
        
        validator = self.env['ai.policy.validator']
        validation_result = validator.validate_sales_order_creation(order_values_for_validation)
        
        if not validation_result['valid']:
            error_msg = "Policy Validation Failed:\n" + "\n".join(validation_result['errors'])
            raise UserError(_(error_msg))
        
        if validation_result['warnings']:
            _logger.warning("Policy Warnings: %s", validation_result['warnings'])
        
        if validation_result['requires_approval']:
            _logger.info("Order requires approval: %s", validation_result['warnings'])
        
        # Create sales order
        order = self.env['sale.order'].create({
            'partner_id': partner.id,
            'order_line': order_lines,
        })
        
        # Add note if approval required
        if validation_result['requires_approval']:
            order.write({
                'note': 'REQUIRES APPROVAL: ' + ', '.join(validation_result['warnings'])
            })
        
        return order
    
    def _create_invoice(self, values):
        """Create an invoice from natural language values"""
        raise UserError(_("Invoice creation is not yet implemented. Coming soon!"))
    
    def _create_partner(self, values):
        """Create a partner/customer with comprehensive contact details"""
        partner_vals = {
            'name': values.get('name') or values.get('partner_name') or 'Unknown',
        }
        
        # Add all optional contact fields
        if values.get('email'):
            partner_vals['email'] = values['email']
        
        if values.get('company'):
            partner_vals['company_name'] = values['company']
        
        if values.get('phone'):
            partner_vals['phone'] = values['phone']
        
        if values.get('mobile'):
            partner_vals['mobile'] = values['mobile']
        
        if values.get('street'):
            partner_vals['street'] = values['street']
        
        if values.get('city'):
            partner_vals['city'] = values['city']
        
        if values.get('zip'):
            partner_vals['zip'] = values['zip']
        
        if values.get('website'):
            partner_vals['website'] = values['website']
        
        if values.get('job_position'):
            partner_vals['function'] = values['job_position']
        
        if values.get('vat'):
            partner_vals['vat'] = values['vat']
        
        # Handle country
        country_name = values.get('country')
        if country_name:
            country = self.env['res.country'].search([('name', 'ilike', country_name)], limit=1)
            if country:
                partner_vals['country_id'] = country.id
                
                # Handle state if provided
                if values.get('state'):
                    state = self.env['res.country.state'].search([
                        ('country_id', '=', country.id),
                        ('name', 'ilike', values['state'])
                    ], limit=1)
                    if state:
                        partner_vals['state_id'] = state.id
        
        partner = self.env['res.partner'].create(partner_vals)
        return partner
    
    def _create_product(self, values):
        """Create a new product"""
        product_vals = {
            'name': values.get('name', 'New Product'),
            'type': values.get('type', 'consu'),  # 'consu' = consumable, 'service', 'product' = storable
            'list_price': float(values.get('list_price', 0.0)),
            # Clear default taxes to match original product configuration
            'taxes_id': [(5, 0, 0)],  # Remove all sale taxes
            'supplier_taxes_id': [(5, 0, 0)],  # Remove all purchase taxes
        }
        
        # Try to find Office Furniture or Saleable category
        category = self.env['product.category'].search([
            ('complete_name', 'ilike', 'Office Furniture')
        ], limit=1)
        
        if not category:
            category = self.env['product.category'].search([
                ('name', 'ilike', 'Saleable')
            ], limit=1)
        
        if category:
            product_vals['categ_id'] = category.id
        
        # Add optional fields
        if values.get('default_code'):
            product_vals['default_code'] = values['default_code']  # Internal reference/SKU
        
        if values.get('standard_price'):
            product_vals['standard_price'] = float(values['standard_price'])  # Cost
        
        product = self.env['product.template'].create(product_vals)
        return product
    
    def _update_product(self, analysis):
        """Update an existing product"""
        product_name = analysis.get('product_name')
        values = analysis.get('values', {})
        
        if not product_name:
            raise UserError(_("Product name is required for updating products."))
        
        # Find the product
        product = self.env['product.template'].search([
            ('name', 'ilike', product_name)
        ], limit=1)
        
        if not product:
            raise UserError(_("Product '%s' not found. Please check the product name.") % product_name)
        
        # Update the product
        update_vals = {}
        if 'list_price' in values:
            update_vals['list_price'] = float(values['list_price'])
        if 'name' in values:
            update_vals['name'] = values['name']
        if 'standard_price' in values:
            update_vals['standard_price'] = float(values['standard_price'])
        if 'type' in values:
            update_vals['type'] = values['type']
        
        if update_vals:
            product.write(update_vals)
        
        return product
    
    def _format_results(self, records, model, query_type, action='create'):
        """Format results for display"""
        if query_type == 'write':
            # For write operations, show confirmation
            if model == 'sale.order':
                record = records
                text = f"✅ Successfully created Sales Order {record.name}\n"
                text += f"Customer: {record.partner_id.name}\n"
                text += f"Total: {record.currency_id.symbol}{record.amount_total:,.2f}\n"
                text += f"Status: {record.state}\n"
                
                html = f"""
                <div style="padding: 10px; background: #d4edda; border: 1px solid #c3e6cb; border-radius: 5px;">
                    <h3 style="color: #155724;">✅ Sales Order Created Successfully</h3>
                    <p><strong>Order:</strong> {record.name}</p>
                    <p><strong>Customer:</strong> {record.partner_id.name}</p>
                    <p><strong>Total:</strong> {record.currency_id.symbol}{record.amount_total:,.2f}</p>
                    <p><strong>Status:</strong> {record.state}</p>
                    <p><strong>Lines:</strong></p>
                    <ul>
                """
                for line in record.order_line:
                    html += f"<li>{line.product_id.name} - Qty: {line.product_uom_qty} - Price: {record.currency_id.symbol}{line.price_unit}</li>"
                html += """
                    </ul>
                </div>
                """
                
                return text, html
            
            elif model == 'res.partner':
                record = records
                text = f"✅ Successfully created Contact: {record.name}\n"
                if record.email:
                    text += f"Email: {record.email}\n"
                if record.phone:
                    text += f"Phone: {record.phone}\n"
                if record.company_name:
                    text += f"Company: {record.company_name}\n"
                if record.function:
                    text += f"Job: {record.function}\n"
                if record.country_id:
                    text += f"Country: {record.country_id.name}\n"
                if record.vat:
                    text += f"VAT: {record.vat}\n"
                
                html = f"""
                <div style="padding: 10px; background: #d4edda; border: 1px solid #c3e6cb; border-radius: 5px;">
                    <h3 style="color: #155724;">✅ Contact Created Successfully</h3>
                    <p><strong>Name:</strong> {record.name}</p>
                """
                if record.email:
                    html += f"<p><strong>Email:</strong> {record.email}</p>"
                if record.phone:
                    html += f"<p><strong>Phone:</strong> {record.phone}</p>"
                if record.mobile:
                    html += f"<p><strong>Mobile:</strong> {record.mobile}</p>"
                if record.company_name:
                    html += f"<p><strong>Company:</strong> {record.company_name}</p>"
                if record.function:
                    html += f"<p><strong>Position:</strong> {record.function}</p>"
                if record.street or record.city:
                    address = []
                    if record.street:
                        address.append(record.street)
                    if record.zip or record.city:
                        city_zip = f"{record.zip} {record.city}".strip()
                        if city_zip:
                            address.append(city_zip)
                    if address:
                        html += f"<p><strong>Address:</strong> {', '.join(address)}</p>"
                if record.country_id:
                    html += f"<p><strong>Country:</strong> {record.country_id.name}</p>"
                if record.vat:
                    html += f"<p><strong>VAT:</strong> {record.vat}</p>"
                if record.website:
                    html += f"<p><strong>Website:</strong> {record.website}</p>"
                html += "</div>"
                
                return text, html
            
            elif model == 'product.template':
                record = records
                
                if action == 'update':
                    text = f"✅ Successfully updated Product: {record.name}\n"
                    text += f"New Price: €{record.list_price:,.2f}\n"
                    
                    html = f"""
                    <div style="padding: 10px; background: #d4edda; border: 1px solid #c3e6cb; border-radius: 5px;">
                        <h3 style="color: #155724;">✅ Product Updated Successfully</h3>
                        <p><strong>Product:</strong> {record.name}</p>
                        <p><strong>New Price:</strong> €{record.list_price:,.2f}</p>
                        <p><strong>Type:</strong> {record.type}</p>
                    </div>
                    """
                else:
                    text = f"✅ Successfully created Product: {record.name}\n"
                    text += f"Price: €{record.list_price:,.2f}\n"
                    
                    html = f"""
                    <div style="padding: 10px; background: #d4edda; border: 1px solid #c3e6cb; border-radius: 5px;">
                        <h3 style="color: #155724;">✅ Product Created Successfully</h3>
                        <p><strong>Product:</strong> {record.name}</p>
                        <p><strong>Price:</strong> €{record.list_price:,.2f}</p>
                        <p><strong>Type:</strong> {record.type}</p>
                    </div>
                    """
                
                return text, html
        
        # For read operations, format table
        if not records:
            return "No records found.", "<p>No records found.</p>"
        
        text = f"Found {len(records)} records:\n\n"
        html = f"<h3>Found {len(records)} records</h3><table class='table table-striped'><thead><tr>"
        
        # Headers
        if records:
            for field in records[0].keys():
                if field != 'id':
                    html += f"<th>{field.replace('_', ' ').title()}</th>"
        html += "</tr></thead><tbody>"
        
        # Rows
        for idx, record in enumerate(records, 1):
            html += "<tr>"
            text += f"{idx}. "
            for field, value in record.items():
                if field != 'id':
                    # Format many2one fields
                    if isinstance(value, list) and len(value) == 2:
                        value = value[1]
                    elif isinstance(value, bool):
                        value = '✓' if value else '✗'
                    
                    text += f"{field}: {value}, "
                    html += f"<td>{value}</td>"
            text += "\n"
            html += "</tr>"
        
        html += "</tbody></table>"
        
        return text.strip(), html
    
    def action_process_query(self):
        """Main action to process the natural language query"""
        self.ensure_one()
        
        if not self.query_text:
            raise UserError(_("Please enter a query."))
        
        # Create query history record
        query_record = self.env['ai.nlq.query'].create_query(self.query_text)
        query_record.mark_processing()
        
        start_time = time.time()
        audit_log_id = None
        
        try:
            # Step 1: Analyze query with AI
            _logger.info(f"Analyzing query: {self.query_text}")
            analysis = self._analyze_query(self.query_text)
            _logger.info(f"Analysis result: {analysis}")
            
            query_record.write({
                'query_type': analysis.get('query_type'),
                'intent': analysis.get('intent'),
                'model_name': analysis.get('model'),
                'raw_ai_response': json.dumps(analysis, indent=2)
            })
            
            # Capture before values for audit (only for write operations)
            before_values = {}
            if analysis.get('query_type') == 'write' and analysis.get('action') == 'update':
                model_name = analysis.get('model')
                if model_name and 'product_name' in analysis.get('values', {}):
                    # For product updates, get current values
                    product_name = analysis.get('product_name')
                    if product_name:
                        products = self.env['product.template'].search([('name', 'ilike', product_name)], limit=1)
                        if products:
                            before_values = {
                                'list_price': products.list_price,
                                'name': products.name
                            }
            
            # Step 2: Execute query
            if analysis.get('query_type') == 'read':
                results = self._execute_read_query(analysis)
                record_ids = [r['id'] for r in results] if results else []
                action = None
                after_values = {}
            else:  # write
                results, action = self._execute_write_query(analysis)
                record_ids = [results.id] if results else []
                # Capture after values
                if results and analysis.get('action') in ['create', 'update']:
                    after_values = {
                        'name': results.name if hasattr(results, 'name') else '',
                        'id': results.id
                    }
                    if hasattr(results, 'list_price'):
                        after_values['list_price'] = results.list_price
                    if hasattr(results, 'amount_total'):
                        after_values['amount_total'] = results.amount_total
                else:
                    after_values = {}
            
            # Step 3: Format results
            result_text, result_html = self._format_results(results, analysis.get('model'), analysis.get('query_type'), action)
            
            execution_time = (time.time() - start_time) * 1000  # Convert to milliseconds
            
            # Calculate field changes
            field_changes = {}
            if before_values and after_values:
                for field in before_values:
                    if field in after_values and before_values[field] != after_values.get(field):
                        field_changes[field] = {
                            'old': before_values[field],
                            'new': after_values[field]
                        }
            
            # Create audit log entry
            if self.env['ir.module.module'].search([('name', '=', 'ai_audit_log'), ('state', '=', 'installed')]):
                # Map action types to valid audit log values
                action = analysis.get('action', 'read')
                if action == 'search_read':
                    action = 'search'
                
                audit_log_id = self.env['ai.audit.log'].log_action(
                    user_prompt=self.query_text,
                    action_type=action,
                    model_name=analysis.get('model'),
                    ai_intent=analysis.get('intent'),
                    record_ids=record_ids,
                    tools_used=['Azure OpenAI', 'Odoo ORM'],
                    before_values=before_values if before_values else None,
                    after_values=after_values if after_values else None,
                    field_changes=field_changes if field_changes else None,
                    status='success',
                    execution_time=execution_time,
                    source='web_ui',
                    ai_response=result_text
                )
            
            # Update query record
            query_record.mark_success(
                result_text=result_text,
                result_html=result_html,
                record_ids=','.join([str(r) for r in record_ids]) if record_ids else '',
                execution_time=execution_time / 1000  # Convert back to seconds for query record
            )
            
            # Update wizard with results
            self.write({
                'result_text': result_text,
                'result_html': result_html
            })
            
            # Return action to show results
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'ai.nlq.processor',
                'res_id': self.id,
                'view_mode': 'form',
                'target': 'new',
                'context': {'show_results': True}
            }
            
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000  # Convert to milliseconds
            error_msg = str(e)
            _logger.error(f"Query processing failed: {error_msg}")
            
            # Create failed audit log entry
            if self.env['ir.module.module'].search([('name', '=', 'ai_audit_log'), ('state', '=', 'installed')]):
                try:
                    self.env['ai.audit.log'].log_action(
                        user_prompt=self.query_text,
                        action_type='search',  # Default to search if analysis failed
                        model_name=analysis.get('model') if 'analysis' in locals() else 'unknown',
                        ai_intent=analysis.get('intent') if 'analysis' in locals() else 'unknown',
                        record_ids=[],
                        tools_used=['Azure OpenAI'],
                        status='failed',
                        error_message=error_msg,
                        execution_time=execution_time,
                        source='web_ui',
                        ai_response=error_msg
                    )
                except Exception as audit_error:
                    _logger.error(f"Failed to create audit log: {audit_error}")
            
            query_record.mark_failed(error_msg)
            query_record.write({'execution_time': execution_time / 1000})  # Convert back to seconds
            
            raise UserError(_("Failed to process query: %s") % error_msg)
    
    def action_new_query(self):
        """Action to start a new query"""
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'ai.nlq.processor',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_query_text': '', 'default_result_text': '', 'default_result_html': ''}
        }
