"""
Order Booker Agent - Feature 1
Parses incoming customer emails, extracts order details, and creates draft sales orders in Odoo
"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from typing import Dict, Any
from services.odoo_client import OdooClient
from services.ai_service import AIService

class OrderBookerAgent:
    def __init__(self):
        self.odoo = OdooClient()
        self.ai = AIService()
    
    def process_email(self, email_content: str) -> Dict[str, Any]:
        """
        Process customer email and create draft sales order
        
        Returns:
            {
                "success": bool,
                "order_id": int (if successful),
                "message": str,
                "extracted_data": dict,
                "errors": list
            }
        """
        result = {
            "success": False,
            "order_id": None,
            "message": "",
            "extracted_data": {},
            "errors": []
        }
        
        try:
            # Step 1: Extract order details using AI
            print("🤖 Extracting order details from email...")
            extracted_data = self.ai.extract_order_from_email(email_content)
            result["extracted_data"] = extracted_data
            print(f"✅ Extracted: {extracted_data}")
            
            # Step 2: Validate extracted data
            if not extracted_data.get("customer_email"):
                result["errors"].append("No customer email found in email")
                result["message"] = "Failed: Missing customer email"
                return result
            
            if not extracted_data.get("products") or len(extracted_data["products"]) == 0:
                result["errors"].append("No products found in email")
                result["message"] = "Failed: No products to order"
                return result
            
            # Step 3: Find or create customer in Odoo
            print(f"\n🔍 Looking up customer: {extracted_data['customer_email']}")
            partner = self.odoo.get_partner_by_email(extracted_data["customer_email"])
            
            if not partner:
                # Create new customer with comprehensive contact details
                print("➕ Creating new customer with full details...")
                
                # Build comprehensive partner values
                partner_values = {
                    'name': extracted_data.get("customer_name", "Unknown Customer"),
                    'email': extracted_data["customer_email"]
                }
                
                # Add optional fields if present
                if extracted_data.get("company"):
                    partner_values['company_name'] = extracted_data['company']
                
                if extracted_data.get("phone"):
                    partner_values['phone'] = extracted_data['phone']
                
                if extracted_data.get("mobile"):
                    partner_values['mobile'] = extracted_data['mobile']
                
                if extracted_data.get("street"):
                    partner_values['street'] = extracted_data['street']
                
                if extracted_data.get("city"):
                    partner_values['city'] = extracted_data['city']
                
                if extracted_data.get("zip"):
                    partner_values['zip'] = extracted_data['zip']
                
                if extracted_data.get("website"):
                    partner_values['website'] = extracted_data['website']
                
                if extracted_data.get("job_position"):
                    partner_values['function'] = extracted_data['job_position']
                
                if extracted_data.get("vat"):
                    partner_values['vat'] = extracted_data['vat']
                
                # Handle country
                country_name = extracted_data.get("country", "Belgium")
                country = self.odoo.get_country_by_name(country_name)
                
                if not country:
                    country = self.odoo.get_country_by_code("BE")
                
                if country:
                    partner_values['country_id'] = country['id']
                    print(f"✅ Setting country: {country['name']}")
                
                # Handle state if provided
                if extracted_data.get("state") and country:
                    # Try to find state/province
                    states = self.odoo.search_read('res.country.state',
                                                   [['country_id', '=', country['id']],
                                                    ['name', 'ilike', extracted_data['state']]],
                                                   ['id', 'name'],
                                                   limit=1)
                    if states:
                        partner_values['state_id'] = states[0]['id']
                
                partner_id = self.odoo.create('res.partner', partner_values)
                print(f"✅ Created customer ID: {partner_id} with comprehensive details")
                
                # Get the created partner to read country
                partner = self.odoo.read('res.partner', [partner_id], ['id', 'country_id'])[0]
            else:
                partner_id = partner['id']
                print(f"✅ Found existing customer ID: {partner_id}")
                # Get full partner data including country
                partner = self.odoo.read('res.partner', [partner_id], ['id', 'country_id'])[0]
            
            # Step 4: Process products and create order lines with taxes
            # Determine tax based on customer's country
            tax_id = None
            if partner.get('country_id'):
                country_id = partner['country_id'][0]
                tax_id = self.odoo.get_tax_for_country(country_id)
                print(f"\n💰 Tax ID for country: {tax_id}")
            
            order_lines = []
            for product_data in extracted_data["products"]:
                print(f"\n🔍 Looking up product: {product_data['name']}")
                product = self.odoo.get_product_by_name(product_data["name"])
                
                if product:
                    print(f"✅ Found product ID: {product['id']}")
                    print(f"💰 Using Odoo list price: {product['list_price']}€")
                    
                    # Always use Odoo's configured pricing
                    line_values = {
                        'product_id': product['id'],
                        'product_uom_qty': product_data.get('quantity', 1),
                        'price_unit': product['list_price']
                    }
                    
                    # Add tax if available
                    if tax_id:
                        line_values['tax_id'] = [(6, 0, [tax_id])]  # Odoo many2many format
                    
                    order_lines.append((0, 0, line_values))
                else:
                    result["errors"].append(f"Product not found: {product_data['name']}")
                    print(f"⚠️ Product not found: {product_data['name']}")
            
            if not order_lines:
                result["message"] = "Failed: No valid products found in Odoo"
                return result
            
            # Step 5: Create draft sales order
            print(f"\n📝 Creating draft sales order...")
            order_values = {
                'partner_id': partner_id,
                'order_line': order_lines,
            }
            
            # Add notes only if present
            if extracted_data.get('notes'):
                order_values['note'] = extracted_data['notes']
            
            order_id = self.odoo.create('sale.order', order_values)
            
            result["success"] = True
            result["order_id"] = order_id
            result["message"] = f"Successfully created draft sales order #{order_id}"
            print(f"\n✅ {result['message']}")
            
            return result
            
        except Exception as e:
            result["errors"].append(str(e))
            result["message"] = f"Error: {str(e)}"
            print(f"\n❌ Error: {str(e)}")
            return result


# Test function
def test_order_booker():
    """Test the order booker with a sample email"""
    
    sample_email = """
    Subject: New Order Request
    From: marie.laurent@techinnov.fr
    
    Hello,
    
    I would like to place an order for our new office in Lyon:
    
    - 5x Acoustic Bloc Screens at $295 each
    - 10x Cabinet with Doors at $140 each
    - 3x Four Person Desk
    
    Please confirm availability and delivery timeline to our Lyon office.
    We need this by end of month for our new department setup.
    
    Best regards,
    
    ---
    Marie Laurent
    Chief Operations Officer
    Tech Innovation Solutions France
    
    📧 marie.laurent@techinnov.fr
    📱 +33 6 12 34 56 78
    ☎️ +33 4 78 90 12 34
    🌐 www.techinnov.fr
    
    📍 125 Avenue Jean Jaurès
       69007 Lyon, Auvergne-Rhône-Alpes
       France
    
    VAT: FR23334175221
    ---
    
    This email and any attachments are confidential.
    """
    
    agent = OrderBookerAgent()
    result = agent.process_email(sample_email)
    
    print("\n" + "="*60)
    print("FINAL RESULT:")
    print("="*60)
    print(f"Success: {result['success']}")
    print(f"Message: {result['message']}")
    print(f"Order ID: {result['order_id']}")
    print(f"Errors: {result['errors']}")
    print("="*60)

if __name__ == "__main__":
    test_order_booker()
