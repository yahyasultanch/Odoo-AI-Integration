from odoo import models, fields

class AIAssistantDashboard(models.TransientModel):
    _name = 'ai.assistant.dashboard'
    _description = 'AI Assistant Dashboard'
    
    name = fields.Char(string='Dashboard', default='AI Assistant Dashboard')
