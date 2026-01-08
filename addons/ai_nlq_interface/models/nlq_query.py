# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import datetime


class NLQQuery(models.Model):
    """Model to store Natural Language Query history"""
    _name = 'ai.nlq.query'
    _description = 'AI Natural Language Query'
    _order = 'create_date desc'
    _rec_name = 'query_text'
    
    query_text = fields.Text(
        string='Query',
        required=True,
        help='Natural language query entered by user'
    )
    
    query_type = fields.Selection([
        ('read', 'Read/Query'),
        ('write', 'Write/Create'),
        ('unknown', 'Unknown')
    ], string='Query Type', default='unknown', required=True)
    
    intent = fields.Char(
        string='Detected Intent',
        help='AI-detected intent from the query'
    )
    
    result_text = fields.Text(
        string='Result',
        help='Formatted result or confirmation message'
    )
    
    result_html = fields.Html(
        string='Result (HTML)',
        help='HTML formatted result for better display'
    )
    
    success = fields.Boolean(
        string='Success',
        default=False,
        help='Whether the query executed successfully'
    )
    
    error_message = fields.Text(
        string='Error Message',
        help='Error details if query failed'
    )
    
    execution_time = fields.Float(
        string='Execution Time (s)',
        help='Time taken to process and execute the query'
    )
    
    user_id = fields.Many2one(
        'res.users',
        string='User',
        default=lambda self: self.env.user,
        required=True,
        readonly=True
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True
    )
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('processing', 'Processing'),
        ('done', 'Done'),
        ('failed', 'Failed')
    ], string='State', default='draft', required=True)
    
    # Metadata
    model_name = fields.Char(
        string='Model',
        help='Odoo model that was queried or modified'
    )
    
    record_ids = fields.Char(
        string='Record IDs',
        help='IDs of records created or queried (comma-separated)'
    )
    
    raw_ai_response = fields.Text(
        string='AI Response (Raw)',
        help='Raw response from AI for debugging'
    )
    
    @api.model
    def create_query(self, query_text):
        """Create a new query record and return it"""
        return self.create({
            'query_text': query_text,
            'state': 'draft'
        })
    
    def mark_processing(self):
        """Mark query as processing"""
        self.write({'state': 'processing'})
    
    def mark_success(self, result_text, result_html=None, **kwargs):
        """Mark query as successful with results"""
        vals = {
            'state': 'done',
            'success': True,
            'result_text': result_text,
        }
        if result_html:
            vals['result_html'] = result_html
        vals.update(kwargs)
        self.write(vals)
    
    def mark_failed(self, error_message):
        """Mark query as failed with error"""
        self.write({
            'state': 'failed',
            'success': False,
            'error_message': error_message
        })
