# -*- coding: utf-8 -*-
{
    'name': 'AI Audit Log',
    'version': '1.0',
    'category': 'Tools',
    'summary': 'Audit logging for AI-driven actions with full transparency',
    'description': """
AI Audit Log Module
===================
Records every AI-driven action with complete transparency:
- User prompt and AI intent
- Tools and operations used
- Record IDs affected
- Before/after values for data changes
- Timestamps and user information
- Success/failure status

Provides comprehensive audit trail for compliance and debugging.
    """,
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'depends': ['base', 'sale', 'ai_nlq_interface'],
    'data': [
        'security/ir.model.access.csv',
        'views/audit_log_views.xml',
        'views/menu_items.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
