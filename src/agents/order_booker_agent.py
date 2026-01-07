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
                # Create new customer
                print("➕ Creating new customer...")
                partner_id = self.odoo.create('res.partner', {
                    'name': extracted_data.get("customer_name", "Unknown Customer"),
                    'email': extracted_data["customer_email"]
                })
                print(f"✅ Created customer ID: {partner_id}")
            else:
                partner_id = partner['id']
                print(f"✅ Found existing customer ID: {partner_id}")
            
            # Step 4: Process products and create order lines
            order_lines = []
            for product_data in extracted_data["products"]:
                print(f"\n🔍 Looking up product: {product_data['name']}")
                product = self.odoo.get_product_by_name(product_data["name"])
                
                if product:
                    print(f"✅ Found product ID: {product['id']}")
                    order_lines.append((0, 0, {
                        'product_id': product['id'],
                        'product_uom_qty': product_data.get('quantity', 1),
                        'price_unit': product_data.get('price', product['list_price'])
                    }))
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
                'note': extracted_data.get('notes', '')
            }
            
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
    Hi there,
    
    I'd like to place an order for the following items:
    
    - 2x Acoustic Bloc Screens at $295 each
    - 3x Cabinet with Doors at $140 each
    
    Please ship to our office address.
    
    Thanks,
    John Smith
    john.smith@techcorp.com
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
