# -*- coding: utf-8 -*-
from odoo import api, fields, models


class NetSession(models.Model):
    _name = 'net.management.session'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'security.tracking.mixin']
    _description = 'Phiên sử dụng'
    _order = 'start_time desc'

    name = fields.Char(required=True, copy=False, default=lambda self: self._generate_code(), tracking=True)
    computer_id = fields.Many2one('net.management.computer', required=True, tracking=True)
    customer_id = fields.Many2one('net.management.customer', tracking=True)
    employee_id = fields.Many2one('net.management.employee', string='Handled By', tracking=True)

    start_time = fields.Datetime(default=fields.Datetime.now, required=True, tracking=True)
    end_time = fields.Datetime(tracking=True)
    duration = fields.Float(compute='_compute_duration', store=False, help='Duration in hours')

    hourly_rate = fields.Float(related='computer_id.hourly_rate', store=False)

    computer_amount = fields.Monetary(compute='_compute_amounts', currency_field='currency_id', store=False)
    service_amount = fields.Monetary(compute='_compute_amounts', currency_field='currency_id', store=False)
    total_amount = fields.Monetary(compute='_compute_amounts', currency_field='currency_id', store=False)

    state = fields.Selection([
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], default='active', required=True, tracking=True)

    session_line_ids = fields.One2many('net.management.session.line', 'session_id')

    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id.id)

    @api.model
    def _generate_code(self):
        return self.env['ir.sequence'].next_by_code('net.management.session') or 'NEW-SESSION'

    @api.depends('start_time', 'end_time')
    def _compute_duration(self):
        for rec in self:
            if rec.start_time and rec.end_time:
                start_dt = fields.Datetime.to_datetime(rec.start_time)
                end_dt = fields.Datetime.to_datetime(rec.end_time)
                delta = end_dt - start_dt
                rec.duration = delta.total_seconds() / 3600.0
            else:
                rec.duration = 0.0

    @api.depends('duration', 'hourly_rate', 'session_line_ids.subtotal')
    def _compute_amounts(self):
        for rec in self:
            rec.computer_amount = (rec.duration or 0.0) * (rec.hourly_rate or 0.0)
            rec.service_amount = sum(rec.session_line_ids.mapped('subtotal'))
            rec.total_amount = rec.computer_amount + rec.service_amount

    def action_end_session(self):
        for rec in self.filtered(lambda r: r.state == 'active'):
            rec.end_time = fields.Datetime.now()
            rec.state = 'completed'
            
            # Award loyalty points
            if rec.customer_id and rec.total_amount > 0:
                loyalty_program = self.env['net.management.loyalty.program'].search([('is_active', '=', True)], limit=1)
                if loyalty_program:
                    points_earned = int(rec.total_amount * loyalty_program.point_award_rate)
                    if points_earned > 0:
                        self.env['net.management.loyalty.points'].create({
                            'customer_id': rec.customer_id.id,
                            'points_earned': points_earned,
                            'reason': f'Tích điểm từ phiên sử dụng {rec.name}',
                            'loyalty_program_id': loyalty_program.id,
                            'session_id': rec.id,
                        })
            
            self.env['net.management.security.log'].log_activity(
                action=f'Session {rec.name} ended.',
                model_name=rec._name,
                record_id=rec.id,
                record_name=rec.name,
                action_type='system_event',
                severity='medium',
                user_id=rec.employee_id.user_id.id if rec.employee_id and rec.employee_id.user_id else self.env.user.id
            )
        return True

    def action_cancel_session(self):
        for rec in self.filtered(lambda r: r.state == 'active'):
            rec.end_time = fields.Datetime.now()
            rec.state = 'cancelled'
        return True

    def action_add_service(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Add Service',
            'res_model': 'net.management.session.line',
            'view_mode': 'form',
            'context': {
                'default_session_id': self.id,
                'default_computer_id': self.computer_id.id,
            },
            'target': 'new',
        }


class NetCafeSessionLine(models.Model):
    _name = 'net.management.session.line'
    _description = 'Chi tiết phiên sử dụng'

    session_id = fields.Many2one('net.management.session', required=True, ondelete='cascade')
    computer_id = fields.Many2one('net.management.computer')
    service_id = fields.Many2one('net.management.service', required=True)
    quantity = fields.Float(default=1.0)
    unit_price = fields.Monetary(currency_field='currency_id')
    subtotal = fields.Monetary(compute='_compute_subtotal', currency_field='currency_id', store=False)

    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id.id)

    @api.onchange('service_id')
    def _onchange_service_id(self):
        for line in self:
            if line.service_id:
                line.unit_price = line.service_id.price

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = (line.quantity or 0.0) * (line.unit_price or 0.0)
