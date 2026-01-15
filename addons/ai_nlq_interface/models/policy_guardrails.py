# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import logging

_logger = logging.getLogger(__name__)


class PolicyGuardrails(models.Model):
    """Policy & Guardrails configuration for AI operations"""
    _name = 'ai.policy.guardrails'
    _description = 'AI Policy & Guardrails'
    
    name = fields.Char(string='Policy Name', required=True)
    active = fields.Boolean(string='Active', default=True)
    policy_type = fields.Selection([
        ('spend_cap', 'Spend Cap'),
        ('fiscal_position', 'Fiscal Position'),
        ('user_permission', 'User Permission'),
        ('approval_required', 'Approval Required')
    ], string='Policy Type', required=True)
    
    # Spend Cap Settings
    max_order_amount = fields.Float(string='Max Order Amount', help='Maximum amount per order')
    max_daily_amount = fields.Float(string='Max Daily Amount', help='Maximum daily spending')
    max_monthly_amount = fields.Float(string='Max Monthly Amount', help='Maximum monthly spending')
    apply_to_user_ids = fields.Many2many('res.users', string='Apply to Users', help='Leave empty for all users')
    apply_to_partner_ids = fields.Many2many('res.partner', string='Apply to Customers', help='Leave empty for all customers')
    
    # Approval Settings
    require_approval_above = fields.Float(string='Require Approval Above', help='Orders above this amount need approval')
    approval_group_id = fields.Many2one('res.groups', string='Approval Group')
    
    # Fiscal Position Settings
    enforce_fiscal_position = fields.Boolean(string='Enforce Fiscal Position', default=True)
    validate_vat_number = fields.Boolean(string='Validate VAT Number', default=False)
    
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    
    @api.model
    def get_active_policies(self, policy_type=None):
        """Get all active policies, optionally filtered by type"""
        domain = [('active', '=', True)]
        if policy_type:
            domain.append(('policy_type', '=', policy_type))
        return self.search(domain)


class PolicyValidator(models.AbstractModel):
    """Service class for validating policies before write operations"""
    _name = 'ai.policy.validator'
    _description = 'Policy Validation Service'
    
    @api.model
    def validate_sales_order_creation_external(self, order_values):
        """
        External XML-RPC compatible method for validating sales orders
        This is a wrapper for external Python agents calling via XML-RPC
        
        Args:
            order_values: dict with partner_id, order_line, etc.
        
        Returns:
            dict with valid, errors, warnings, requires_approval
        """
        return self.validate_sales_order_creation(order_values)
    
    @api.model
    def validate_sales_order_creation(self, order_values, user=None):
        """
        Validate sales order creation against all active policies
        
        Args:
            order_values: dict with partner_id, order_lines, etc.
            user: res.users record (defaults to current user)
            
        Returns:
            dict: {
                'valid': bool,
                'errors': list of error messages,
                'warnings': list of warning messages,
                'requires_approval': bool
            }
        """
        if not user:
            user = self.env.user
        
        result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'requires_approval': False
        }
        
        # Get partner
        partner_id = order_values.get('partner_id')
        if not partner_id:
            result['errors'].append("No customer specified")
            result['valid'] = False
            return result
        
        partner = self.env['res.partner'].browse(partner_id)
        
        # Calculate order total
        order_total = self._calculate_order_total(order_values)
        
        # Validate spend caps
        spend_cap_result = self._validate_spend_caps(user, partner, order_total)
        result['errors'].extend(spend_cap_result['errors'])
        result['warnings'].extend(spend_cap_result['warnings'])
        if spend_cap_result['requires_approval']:
            result['requires_approval'] = True
        
        # Validate fiscal position
        fiscal_result = self._validate_fiscal_position(partner, order_values)
        result['errors'].extend(fiscal_result['errors'])
        result['warnings'].extend(fiscal_result['warnings'])
        
        # Validate user permissions
        permission_result = self._validate_user_permissions(user, order_total)
        result['errors'].extend(permission_result['errors'])
        
        if result['errors']:
            result['valid'] = False
        
        return result
    
    def _calculate_order_total(self, order_values):
        """Calculate total amount from order values"""
        total = 0.0
        order_lines = order_values.get('order_line', [])
        
        for line_cmd in order_lines:
            if line_cmd[0] == 0:  # Create command
                line_vals = line_cmd[2]
                qty = line_vals.get('product_uom_qty', 1)
                price = line_vals.get('price_unit', 0)
                total += qty * price
        
        return total
    
    def _validate_spend_caps(self, user, partner, order_total):
        """Validate order amount against spend cap policies"""
        result = {'errors': [], 'warnings': [], 'requires_approval': False}
        
        policies = self.env['ai.policy.guardrails'].get_active_policies('spend_cap')
        
        for policy in policies:
            # Check if policy applies to this user
            if policy.apply_to_user_ids and user not in policy.apply_to_user_ids:
                continue
            
            # Check if policy applies to this customer
            if policy.apply_to_partner_ids and partner not in policy.apply_to_partner_ids:
                continue
            
            # Check max order amount
            if policy.max_order_amount > 0 and order_total > policy.max_order_amount:
                result['errors'].append(
                    f"Order amount €{order_total:,.2f} exceeds maximum allowed €{policy.max_order_amount:,.2f} (Policy: {policy.name})"
                )
            
            # Check daily limit
            if policy.max_daily_amount > 0:
                daily_total = self._get_user_daily_total(user)
                if daily_total + order_total > policy.max_daily_amount:
                    result['errors'].append(
                        f"Order would exceed daily limit. Current: €{daily_total:,.2f}, Limit: €{policy.max_daily_amount:,.2f} (Policy: {policy.name})"
                    )
            
            # Check monthly limit
            if policy.max_monthly_amount > 0:
                monthly_total = self._get_user_monthly_total(user)
                if monthly_total + order_total > policy.max_monthly_amount:
                    result['warnings'].append(
                        f"Order would exceed monthly limit. Current: €{monthly_total:,.2f}, Limit: €{policy.max_monthly_amount:,.2f} (Policy: {policy.name})"
                    )
        
        # Check approval requirements
        approval_policies = self.env['ai.policy.guardrails'].get_active_policies('approval_required')
        for policy in approval_policies:
            if policy.require_approval_above > 0 and order_total > policy.require_approval_above:
                result['requires_approval'] = True
                result['warnings'].append(
                    f"Order amount €{order_total:,.2f} requires approval (threshold: €{policy.require_approval_above:,.2f})"
                )
        
        return result
    
    def _validate_fiscal_position(self, partner, order_values):
        """Validate fiscal position and tax configuration"""
        result = {'errors': [], 'warnings': []}
        
        policies = self.env['ai.policy.guardrails'].get_active_policies('fiscal_position')
        
        if not policies:
            return result
        
        for policy in policies:
            # Validate VAT number if required
            if policy.validate_vat_number:
                if partner.country_id and partner.country_id.code != 'BE':
                    # Non-Belgian customers should have VAT for intra-EU
                    if partner.country_id.code in self._get_eu_country_codes():
                        if not partner.vat:
                            result['warnings'].append(
                                f"Intra-EU customer {partner.name} from {partner.country_id.name} should have VAT number"
                            )
            
            # Check fiscal position assignment
            if policy.enforce_fiscal_position and partner.country_id:
                fiscal_position = self._get_fiscal_position_for_partner(partner)
                if not fiscal_position:
                    result['warnings'].append(
                        f"No fiscal position configured for {partner.country_id.name}"
                    )
        
        return result
    
    def _validate_user_permissions(self, user, order_total):
        """Validate user has permission to create orders"""
        result = {'errors': []}
        
        # Check if user is in Settings group (required for AI Assistant)
        if not user.has_group('base.group_system'):
            result['errors'].append(
                "User does not have permission to create sales orders via AI Assistant"
            )
        
        # Additional role-based checks can be added here
        policies = self.env['ai.policy.guardrails'].get_active_policies('user_permission')
        for policy in policies:
            if policy.apply_to_user_ids and user in policy.apply_to_user_ids:
                if policy.max_order_amount > 0 and order_total > policy.max_order_amount:
                    result['errors'].append(
                        f"User {user.name} is not authorized to create orders above €{policy.max_order_amount:,.2f}"
                    )
        
        return result
    
    def _get_user_daily_total(self, user):
        """Get total orders created by user today"""
        today = fields.Date.context_today(self)
        orders = self.env['sale.order'].search([
            ('create_uid', '=', user.id),
            ('create_date', '>=', today),
            ('state', 'not in', ['cancel'])
        ])
        return sum(orders.mapped('amount_total'))
    
    def _get_user_monthly_total(self, user):
        """Get total orders created by user this month"""
        today = fields.Date.context_today(self)
        month_start = today.replace(day=1)
        orders = self.env['sale.order'].search([
            ('create_uid', '=', user.id),
            ('create_date', '>=', month_start),
            ('state', 'not in', ['cancel'])
        ])
        return sum(orders.mapped('amount_total'))
    
    def _get_fiscal_position_for_partner(self, partner):
        """Get appropriate fiscal position for partner"""
        # Search for fiscal position based on country
        fiscal_position = self.env['account.fiscal.position'].search([
            ('country_id', '=', partner.country_id.id),
            ('company_id', 'in', [False, self.env.company.id])
        ], limit=1)
        
        return fiscal_position
    
    def _get_eu_country_codes(self):
        """Get list of EU country codes"""
        return [
            'AT', 'BE', 'BG', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR',
            'DE', 'GR', 'HU', 'IE', 'IT', 'LV', 'LT', 'LU', 'MT', 'NL',
            'PL', 'PT', 'RO', 'SK', 'SI', 'ES', 'SE'
        ]
