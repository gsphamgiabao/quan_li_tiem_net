# -*- coding: utf-8 -*-

from odoo import models, fields

class Promotion(models.Model):
    _name = 'quan_li_tiem_net.promotion'
    _description = 'Quản lí khuyến mãi'

    name = fields.Char(string='Tên khuyến mãi', required=True)
    description = fields.Text(string='Mô tả')
    start_date = fields.Date(string='Ngày bắt đầu')
    end_date = fields.Date(string='Ngày kết thúc')
    discount_percentage = fields.Float(string='Phần trăm giảm giá')
