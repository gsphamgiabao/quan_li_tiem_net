# -*- coding: utf-8 -*-
from odoo import api, fields, models


class NetManagementComputer(models.Model):
    _name = 'net.management.computer'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'security.tracking.mixin']
    _description = 'Net Management Computer'
    _order = 'name'

    name = fields.Char(required=True, tracking=True)
    computer_code = fields.Char(required=True, copy=False, index=True, default=lambda self: self._generate_code(), tracking=True)
    location = fields.Char(tracking=True)
    manager_id = fields.Many2one('net.management.employee', string='Managed By', tracking=True)
    computer_type = fields.Selection([
        ('standard', 'Standard'),
        ('gaming', 'Gaming'),
        ('vip', 'VIP'),
    ], default='standard', required=True, tracking=True)
    status = fields.Selection([
        ('available', 'Available'),
        ('in_use', 'In Use'),
        ('maintenance', 'Maintenance'),
        ('offline', 'Offline'),
    ], default='offline', required=True, tracking=True)
    hourly_rate = fields.Float(default=10000.0, tracking=True)
    purchase_date = fields.Date(tracking=True)
    warranty_expiry = fields.Date(tracking=True)
    total_sessions = fields.Integer(compute='_compute_totals', store=False)
    total_revenue = fields.Monetary(compute='_compute_totals', currency_field='currency_id', store=False)
    description = fields.Text(tracking=True)

    current_session_id = fields.Many2one('net.management.session', string='Current Session', compute='_compute_current_session', store=False)

    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id.id)

    @api.model
    def _generate_code(self):
        return self.env['ir.sequence'].next_by_code('net.management.computer') or 'NEW-COMPUTER'

    @api.depends('name')
    def _compute_totals(self):
        session_model = self.env['net.management.session']
        for computer in self:
            sessions = session_model.search([('computer_id', '=', computer.id), ('state', '=', 'completed')])
            computer.total_sessions = len(sessions)
            computer.total_revenue = sum(s.total_amount for s in sessions)

    @api.depends('status')
    def _compute_current_session(self):
        for computer in self:
            session = self.env['net.management.session'].search([
                ('computer_id', '=', computer.id),
                ('state', '=', 'active')
            ], limit=1)
            computer.current_session_id = session

    def action_start_maintenance(self):
        for rec in self:
            if rec.status == 'available':
                rec.status = 'maintenance'
                self.env['net.management.security.log'].log_activity(
                    action=f'Computer {rec.name} ({rec.computer_code}) started maintenance.',
                    model_name=rec._name,
                    record_id=rec.id,
                    record_name=rec.name,
                    action_type='system_event',
                    severity='medium'
                )
        return True

    def action_end_maintenance(self):
        for rec in self:
            if rec.status == 'maintenance':
                rec.status = 'available'
        return True

    def action_turn_off(self):
        for rec in self:
            if rec.status not in ('offline', 'maintenance'):
                rec.status = 'offline'
        return True

    def action_turn_on(self):
        for rec in self:
            if rec.status == 'offline':
                rec.status = 'available'
        return True
