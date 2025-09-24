# -*- coding: utf-8 -*-
from odoo import api, fields, models


class NetManagementService(models.Model):
    _name = 'net.management.service'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'security.tracking.mixin']
    _description = 'Net Management Service'
    _order = 'name'

    name = fields.Char(required=True, tracking=True)
    service_code = fields.Char(required=True, copy=False, index=True, default=lambda self: self._generate_code(), tracking=True)
    service_type = fields.Selection([
        ('food', 'Food'),
        ('drink', 'Drink'),
        ('snack', 'Snack'),
        ('other', 'Other'),
    ], default='other', required=True, tracking=True)
    price = fields.Monetary(required=True, default=0.0, currency_field='currency_id', tracking=True)
    cost = fields.Monetary(default=0.0, currency_field='currency_id', tracking=True)
    is_active = fields.Boolean(default=True, tracking=True)
    description = fields.Text()

    total_quantity_sold = fields.Float(compute='_compute_stats', store=False)
    total_revenue = fields.Monetary(compute='_compute_stats', currency_field='currency_id', store=False)
    profit_margin = fields.Float(compute='_compute_stats', store=False)

    session_line_ids = fields.One2many('net.management.session.line', 'service_id')

    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id.id)

    @api.model
    def _generate_code(self):
        return self.env['ir.sequence'].next_by_code('net.management.service') or 'NEW-SERVICE'

    def action_activate(self):
        for rec in self:
            rec.is_active = True
        return True

    def action_deactivate(self):
        for rec in self:
            rec.is_active = False
        return True

    def action_view_sales(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Lịch sử bán',
            'res_model': 'net.management.session.line',
            'view_mode': 'list,form',
            'domain': [('service_id', '=', self.id)],
            'target': 'current',
        }

    @api.depends('session_line_ids.quantity', 'session_line_ids.unit_price', 'cost')
    def _compute_stats(self):
        for service in self:
            total_qty = sum(service.session_line_ids.mapped('quantity'))
            total_rev = sum(line.subtotal for line in service.session_line_ids)
            total_cost = sum(l.quantity * service.cost for l in service.session_line_ids)
            service.total_quantity_sold = total_qty
            service.total_revenue = total_rev
            service.profit_margin = (total_rev - total_cost) / total_rev if total_rev else 0.0
