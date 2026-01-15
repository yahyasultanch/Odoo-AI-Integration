# -*- coding: utf-8 -*-
from odoo import models, fields, api
import json


class AIAuditLog(models.Model):
    _name = 'ai.audit.log'
    _description = 'AI Action Audit Log'
    _order = 'create_date desc'
    _rec_name = 'action_type'
    
    # Basic Information
    user_id = fields.Many2one('res.users', string='User', required=True, default=lambda self: self.env.user, readonly=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company, readonly=True)
    create_date = fields.Datetime(string='Timestamp', readonly=True)
    
    # AI Request Details
    user_prompt = fields.Text(string='User Prompt', required=True, readonly=True, help="Original natural language query from user")
    ai_intent = fields.Char(string='AI Intent', readonly=True, help="Detected intent (e.g., 'create_sales_order', 'update_product')")
    action_type = fields.Selection([
        ('read', 'Read'),
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
        ('search', 'Search'),
    ], string='Action Type', required=True, readonly=True)
    
    # Execution Details
    model_name = fields.Char(string='Model', readonly=True, help="Odoo model affected (e.g., 'sale.order', 'product.product')")
    record_ids = fields.Char(string='Record IDs', readonly=True, help="IDs of records affected (JSON array)")
    tools_used = fields.Text(string='Tools Used', readonly=True, help="AI tools/methods used (JSON array)")
    
    # Data Changes
    before_values = fields.Text(string='Before Values', readonly=True, help="Record state before changes (JSON)")
    after_values = fields.Text(string='After Values', readonly=True, help="Record state after changes (JSON)")
    field_changes = fields.Text(string='Field Changes', readonly=True, help="Summary of changed fields (JSON)")
    
    # Execution Result
    status = fields.Selection([
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('partial', 'Partial Success'),
    ], string='Status', required=True, default='success', readonly=True)
    error_message = fields.Text(string='Error Message', readonly=True)
    execution_time = fields.Float(string='Execution Time (ms)', readonly=True, help="Time taken to execute action")
    
    # Additional Context
    source = fields.Selection([
        ('web_ui', 'Web UI'),
        ('api', 'API'),
        ('email', 'Email'),
        ('external', 'External Agent'),
    ], string='Source', default='web_ui', readonly=True)
    ip_address = fields.Char(string='IP Address', readonly=True)
    session_id = fields.Char(string='Session ID', readonly=True)
    ai_response = fields.Text(string='AI Response', readonly=True, help="AI's response to the user")
    
    # Computed Fields
    record_count = fields.Integer(string='Records Affected', compute='_compute_record_count', store=True)
    has_errors = fields.Boolean(string='Has Errors', compute='_compute_has_errors', store=True)
    
    @api.depends('record_ids')
    def _compute_record_count(self):
        """Count number of records affected"""
        for log in self:
            if log.record_ids:
                try:
                    ids = json.loads(log.record_ids)
                    log.record_count = len(ids) if isinstance(ids, list) else 1
                except:
                    log.record_count = 0
            else:
                log.record_count = 0
    
    @api.depends('status')
    def _compute_has_errors(self):
        """Check if log has errors"""
        for log in self:
            log.has_errors = log.status in ['failed', 'partial']
    
    @api.model
    def log_action(self, user_prompt, action_type, model_name, **kwargs):
        """
        Create audit log entry for AI action
        
        Args:
            user_prompt (str): Original user query
            action_type (str): Type of action (read/create/update/delete/search)
            model_name (str): Odoo model name
            **kwargs: Additional fields (ai_intent, record_ids, tools_used, etc.)
        
        Returns:
            ai.audit.log: Created log record
        """
        values = {
            'user_prompt': user_prompt,
            'action_type': action_type,
            'model_name': model_name,
            'ai_intent': kwargs.get('ai_intent'),
            'record_ids': json.dumps(kwargs.get('record_ids', [])) if kwargs.get('record_ids') else None,
            'tools_used': json.dumps(kwargs.get('tools_used', [])) if kwargs.get('tools_used') else None,
            'before_values': json.dumps(kwargs.get('before_values', {})) if kwargs.get('before_values') else None,
            'after_values': json.dumps(kwargs.get('after_values', {})) if kwargs.get('after_values') else None,
            'field_changes': json.dumps(kwargs.get('field_changes', {})) if kwargs.get('field_changes') else None,
            'status': kwargs.get('status', 'success'),
            'error_message': kwargs.get('error_message'),
            'execution_time': kwargs.get('execution_time'),
            'source': kwargs.get('source', 'web_ui'),
            'ip_address': kwargs.get('ip_address'),
            'session_id': kwargs.get('session_id'),
            'ai_response': kwargs.get('ai_response'),
        }
        
        return self.create(values)
    
    def action_view_record(self):
        """Open the affected record(s)"""
        self.ensure_one()
        if not self.model_name or not self.record_ids:
            return
        
        try:
            record_ids = json.loads(self.record_ids)
            if not isinstance(record_ids, list):
                record_ids = [record_ids]
            
            return {
                'type': 'ir.actions.act_window',
                'name': f'{self.model_name} Records',
                'res_model': self.model_name,
                'domain': [('id', 'in', record_ids)],
                'view_mode': 'list,form',
                'target': 'current',
            }
        except:
            return
    
    def get_field_changes_summary(self):
        """Get human-readable summary of field changes"""
        self.ensure_one()
        if not self.field_changes:
            return "No changes"
        
        try:
            changes = json.loads(self.field_changes)
            lines = []
            for field, change in changes.items():
                old = change.get('old', 'None')
                new = change.get('new', 'None')
                lines.append(f"{field}: {old} → {new}")
            return "\n".join(lines)
        except:
            return "Unable to parse changes"
