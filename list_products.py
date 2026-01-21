from src.services.odoo_client import OdooClient

client = OdooClient()
products = client.search_read('product.product', [('sale_ok', '=', True)], ['name', 'list_price'])

print("\n=== AVAILABLE PRODUCTS ===\n")
for product in products:
    print(f"{product['name']:50} €{product['list_price']:,.2f}")
print(f"\nTotal: {len(products)} products")
