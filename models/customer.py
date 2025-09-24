# -*- coding: utf-8 -*-
from odoo import api, fields, models


class NetManagementCustomer(models.Model):
    _name = 'net.management.customer'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'security.tracking.mixin']
    _description = 'Net Management Customer'
    _order = 'name'

    name = fields.Char(required=True, tracking=True)
    phone = fields.Char(tracking=True)
    email = fields.Char(tracking=True)
    gender = fields.Selection([('male', 'Nam'), ('female', 'Nữ')])
    birth_date = fields.Date()
    id_card = fields.Char()
    registration_date = fields.Date(default=fields.Date.today)

    total_sessions = fields.Integer(compute='_compute_totals', store=True)
    total_spent = fields.Monetary(
        compute='_compute_totals',
        currency_field='currency_id',
        store=True
    )
    last_visit = fields.Datetime(compute='_compute_totals', store=True)

    address = fields.Char()
    notes = fields.Text()

    customer_type = fields.Selection([
        ('regular', 'Khách thường'),
        ('member', 'Thành viên'),
        ('vip', 'VIP'),
    ], default='regular', required=True, tracking=True)

    session_ids = fields.One2many('net.management.session', 'customer_id')
    loyalty_points_ids = fields.One2many('net.management.loyalty.points', 'customer_id', string='Điểm khách hàng thân thiết')
    current_loyalty_points = fields.Integer(compute='_compute_current_loyalty_points', store=True, string='Điểm hiện tại')

    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id.id
    )

    def action_upgrade_to_vip(self):
        for rec in self:
            rec.customer_type = 'vip'
        return True

    def action_downgrade_to_regular(self):
        for rec in self:
            rec.customer_type = 'regular'
        return True

    def action_view_sessions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Lịch sử phiên sử dụng',
            'res_model': 'net.management.session',
            'view_mode': 'list,form',
            'domain': [('customer_id', '=', self.id)],
            'target': 'current',
        }

    @api.depends('session_ids.state', 'session_ids.total_amount', 'session_ids.start_time')
    def _compute_totals(self):
        for customer in self:
            sessions = customer.session_ids.filtered(lambda s: s.state == 'completed')
            customer.total_sessions = len(sessions)
            customer.total_spent = sum(s.total_amount for s in sessions)
            customer.last_visit = max((s.start_time for s in sessions), default=False)

    @api.depends('loyalty_points_ids.points_earned', 'loyalty_points_ids.points_redeemed')
    def _compute_current_loyalty_points(self):
        for customer in self:
            total_earned = sum(customer.loyalty_points_ids.mapped('points_earned'))
            total_redeemed = sum(customer.loyalty_points_ids.mapped('points_redeemed'))
            customer.current_loyalty_points = total_earned - total_redeemed
