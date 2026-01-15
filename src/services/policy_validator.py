"""
Policy Validator for Order Booker Agent (external Python service)
Validates against Odoo policies before creating orders
"""
from typing import Dict, Any, List


class PolicyValidator:
    def __init__(self, odoo_client):
        self.odoo = odoo_client
    
    def validate_order_creation(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate order creation against Odoo policies
        
        Args:
            order_data: {
                'partner_id': int,
                'order_lines': [(0, 0, {...})],
                'order_total': float
            }
        
        Returns:
            {
                'valid': bool,
                'errors': list,
                'warnings': list,
                'requires_approval': bool
            }
        """
        try:
            # Call Odoo's policy validator using the external-friendly method
            models = self.odoo._get_models_proxy()
            result = models.execute_kw(
                self.odoo.db, self.odoo.uid, self.odoo.password,
                'ai.policy.validator', 'validate_sales_order_creation_external',
                [order_data]  # Pass as positional argument
            )
            
            return result
            
        except Exception as e:
            # If policy validation fails, log and BLOCK order for safety
            print(f"❌ Policy validation error: {str(e)}")
            return {
                'valid': False,
                'errors': [f"Policy validation unavailable: {str(e)}"],
                'warnings': [],
                'requires_approval': False
            }
    
    def calculate_order_total(self, order_lines: List) -> float:
        """Calculate total from order lines"""
        total = 0.0
        for line_cmd in order_lines:
            if line_cmd[0] == 0:  # Create command
                line_vals = line_cmd[2]
                qty = line_vals.get('product_uom_qty', 1)
                price = line_vals.get('price_unit', 0)
                total += qty * price
        return total
