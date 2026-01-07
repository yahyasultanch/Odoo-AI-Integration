"""
Check installed Odoo modules and install required ones
"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent / 'src'))

from services.odoo_client import OdooClient

def check_and_install_modules():
    odoo = OdooClient()
    
    # Check if Sales module is installed
    print("Checking installed modules...")
    modules = odoo.search_read('ir.module.module',
                              [['name', 'in', ['sale_management', 'sale', 'product']]],
                              ['name', 'state'])
    
    print("\nModule Status:")
    for module in modules:
        print(f"  {module['name']}: {module['state']}")
    
    # Check if we can access products
    try:
        products = odoo.search('product.template', [], limit=5)
        print(f"\n✅ Found {len(products)} products")
        if products:
            product_data = odoo.read('product.template', products[:3], ['name', 'list_price'])
            print("\nSample products:")
            for p in product_data:
                print(f"  - {p['name']}: ${p['list_price']}")
    except Exception as e:
        print(f"\n❌ Cannot access products: {e}")

if __name__ == "__main__":
    check_and_install_modules()
