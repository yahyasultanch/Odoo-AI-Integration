# -*- coding: utf-8 -*-
{
    'name': 'AI Natural Language Query Interface',
    'version': '1.0.0',
    'category': 'Administration',
    'summary': 'AI-powered natural language interface for querying and managing Odoo data',
    'description': """
        AI Natural Language Query Interface
        ====================================
        
        Features:
        ---------
        * Query Odoo data using natural language (e.g., "Show top 10 overdue invoices")
        * Create records using natural language (e.g., "Create sales order for Company X")
        * Admin-only access with full read/write capabilities
        * Query history tracking for audit and learning
        * Powered by Azure OpenAI
        
        Use Cases:
        ----------
        * Quick data queries without navigating menus
        * Rapid sales order creation via natural language
        * Business intelligence queries
        * Administrative operations
    """,
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'sale',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/dashboard_views.xml',
        'views/nlq_query_views.xml',
        'views/policy_guardrails_views.xml',
        'views/menu_items.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
