# -*- coding: utf-8 -*-
from odoo import api, fields, models

class NetManagementLoyaltyProgram(models.Model):
    _name = 'net.management.loyalty.program'
    _description = 'Chương trình khách hàng thân thiết'
    _order = 'name'

    name = fields.Char('Tên chương trình', required=True)
    point_award_rate = fields.Float('Tỷ lệ tích điểm (điểm/đơn vị tiền)', default=1.0)
    redemption_rules = fields.Text('Quy tắc đổi điểm')
    is_active = fields.Boolean('Kích hoạt', default=True)
    
    company_id = fields.Many2one('res.company', string='Công ty', 
                                default=lambda self: self.env.company)

class NetManagementLoyaltyPoints(models.Model):
    _name = 'net.management.loyalty.points'
    _description = 'Điểm khách hàng thân thiết'
    _order = 'create_date desc'

    customer_id = fields.Many2one('net.management.customer', 'Khách hàng', required=True, ondelete='cascade')
    points_earned = fields.Integer('Điểm tích lũy')
    points_redeemed = fields.Integer('Điểm đã đổi')
    transaction_date = fields.Datetime('Ngày giao dịch', default=fields.Datetime.now)
    reason = fields.Char('Lý do')
    
    loyalty_program_id = fields.Many2one('net.management.loyalty.program', 'Chương trình')
    session_id = fields.Many2one('net.management.session', 'Phiên sử dụng')
    
    company_id = fields.Many2one('res.company', string='Công ty', 
                                default=lambda self: self.env.company)
