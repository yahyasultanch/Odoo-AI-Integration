"""
Odoo API client wrapper for interacting with Odoo via XML-RPC
"""
import xmlrpc.client
import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

class OdooClient:
    def __init__(self):
        self.url = os.getenv("ODOO_URL")
        self.db = os.getenv("ODOO_DB")
        self.username = os.getenv("ODOO_USERNAME")
        self.password = os.getenv("ODOO_PASSWORD")
        self.uid = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Odoo"""
        common = xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/common')
        self.uid = common.authenticate(self.db, self.username, self.password, {})
        if not self.uid:
            raise Exception("Failed to authenticate with Odoo")
    
    def get_user_company_id(self) -> int:
        """Get the current user's company ID"""
        users = self.read('res.users', [self.uid], ['company_id'])
        return users[0]['company_id'][0] if users and users[0].get('company_id') else None
    
    def _get_models_proxy(self):
        """Get models proxy for executing API calls"""
        return xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/object')
    
    def search(self, model: str, domain: List, limit: Optional[int] = None) -> List[int]:
        """Search for records"""
        models = self._get_models_proxy()
        kwargs = {}
        if limit:
            kwargs['limit'] = limit
        return models.execute_kw(self.db, self.uid, self.password,
                                model, 'search', [domain], kwargs)
    
    def read(self, model: str, ids: List[int], fields: List[str]) -> List[Dict]:
        """Read record data"""
        models = self._get_models_proxy()
        return models.execute_kw(self.db, self.uid, self.password,
                                model, 'read', [ids], {'fields': fields})
    
    def create(self, model: str, values: Dict) -> int:
        """Create a new record"""
        models = self._get_models_proxy()
        return models.execute_kw(self.db, self.uid, self.password,
                                model, 'create', [values])
    
    def write(self, model: str, ids: List[int], values: Dict) -> bool:
        """Update existing records"""
        models = self._get_models_proxy()
        return models.execute_kw(self.db, self.uid, self.password,
                                model, 'write', [ids, values])
    
    def search_read(self, model: str, domain: List, fields: List[str], 
                    limit: Optional[int] = None) -> List[Dict]:
        """Search and read in one call"""
        models = self._get_models_proxy()
        kwargs = {'fields': fields}
        if limit:
            kwargs['limit'] = limit
        return models.execute_kw(self.db, self.uid, self.password,
                                model, 'search_read', [domain], kwargs)
    
    def get_partner_by_email(self, email: str) -> Optional[Dict]:
        """Find a partner (customer/supplier) by email"""
        partners = self.search_read('res.partner', 
                                    [['email', '=', email]], 
                                    ['id', 'name', 'email'])
        return partners[0] if partners else None
    
    def get_product_by_name(self, product_name: str) -> Optional[Dict]:
        """Find a product by name (fuzzy match) - returns product.product variant"""
        # First find product template
        templates = self.search_read('product.template',
                                    [['name', 'ilike', product_name]],
                                    ['id', 'name', 'list_price'],
                                    limit=1)
        if not templates:
            return None
        
        # Get product.product variant for this template
        variants = self.search_read('product.product',
                                   [['product_tmpl_id', '=', templates[0]['id']]],
                                   ['id', 'name', 'list_price'],
                                   limit=1)
        return variants[0] if variants else None    
    def get_country_by_name(self, country_name: str) -> Optional[Dict]:
        """Find a country by name"""
        countries = self.search_read('res.country',
                                     [['name', 'ilike', country_name]],
                                     ['id', 'name', 'code'],
                                     limit=1)
        return countries[0] if countries else None
    
    def get_country_by_code(self, country_code: str) -> Optional[Dict]:
        """Find a country by ISO code (e.g., 'BE', 'NL', 'FR')"""
        countries = self.search_read('res.country',
                                     [['code', '=', country_code.upper()]],
                                     ['id', 'name', 'code'],
                                     limit=1)
        return countries[0] if countries else None
    
    def get_tax_for_country(self, country_id: int) -> Optional[int]:
        """
        Get appropriate sales tax based on country
        Belgium (BE): 21% VAT
        Other countries: 0% (export/intra-community)
        """
        # Get country code
        country = self.read('res.country', [country_id], ['code'])[0]
        
        # Get user's company to filter taxes
        company_id = self.get_user_company_id()
        
        if country['code'] == 'BE':
            # Belgium 21% VAT - search for standard VAT tax
            domain = [['amount', '=', 21], 
                     ['type_tax_use', '=', 'sale'],
                     ['active', '=', True]]
            if company_id:
                domain.append(['company_id', '=', company_id])
            
            taxes = self.search_read('account.tax', domain,
                                    ['id', 'name', 'amount'],
                                    limit=1)
        else:
            # Other countries - 0% tax (export)
            domain = [['amount', '=', 0], 
                     ['type_tax_use', '=', 'sale'],
                     ['active', '=', True]]
            if company_id:
                domain.append(['company_id', '=', company_id])
            
            taxes = self.search_read('account.tax', domain,
                                    ['id', 'name', 'amount'],
                                    limit=1)
        
        return taxes[0]['id'] if taxes else None