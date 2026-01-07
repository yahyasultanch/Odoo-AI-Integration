"""
Test Odoo API connection using XML-RPC
"""
import xmlrpc.client
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_odoo_connection():
    """Test if we can connect to Odoo and authenticate"""
    try:
        url = os.getenv("ODOO_URL")
        db = os.getenv("ODOO_DB")
        username = os.getenv("ODOO_USERNAME")
        password = os.getenv("ODOO_PASSWORD")
        
        print("Testing Odoo API connection...")
        print(f"URL: {url}")
        print(f"Database: {db}")
        print(f"Username: {username}")
        print("\nAttempting to authenticate...")
        
        # Connect to common endpoint
        common = xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/common')
        
        # Get version info
        version_info = common.version()
        print(f"\n✅ Odoo Server Connected!")
        print(f"   Server Version: {version_info['server_version']}")
        print(f"   Protocol Version: {version_info['protocol_version']}")
        
        # Authenticate
        uid = common.authenticate(db, username, password, {})
        
        if uid:
            print(f"\n✅ Authentication Successful!")
            print(f"   User ID: {uid}")
            
            # Test access to models
            models = xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/object')
            
            # Get user information
            user_info = models.execute_kw(db, uid, password,
                'res.users', 'read', [uid], {'fields': ['name', 'login', 'company_id']})
            
            print(f"\n✅ API Access Verified!")
            print(f"   User Name: {user_info[0]['name']}")
            print(f"   Login: {user_info[0]['login']}")
            print(f"   Company: {user_info[0]['company_id'][1]}")
            
            # Test searching for partners
            partner_ids = models.execute_kw(db, uid, password,
                'res.partner', 'search', [[]], {'limit': 5})
            partner_count = models.execute_kw(db, uid, password,
                'res.partner', 'search_count', [[]])
            
            print(f"\n✅ Data Access Working!")
            print(f"   Total Partners: {partner_count}")
            print(f"   Sample Partner IDs: {partner_ids}")
            
            return True
        else:
            print("\n❌ Authentication failed - invalid credentials")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: Failed to connect to Odoo")
        print(f"   {type(e).__name__}: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_odoo_connection()
    exit(0 if success else 1)
