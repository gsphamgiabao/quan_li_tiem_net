# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import timedelta
import logging

_logger = logging.getLogger(__name__)


class NetManagementExpense(models.Model):
    _name = 'net.management.expense'
    _description = 'Quản lý chi tiêu nội bộ'
    _order = 'date desc, id desc'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'security.tracking.mixin']

    name = fields.Char('Tên khoản chi', required=True, tracking=True)
    expense_code = fields.Char('Mã khoản chi', required=True, copy=False, 
                              default=lambda self: _('New'), tracking=True)
    
    # Thông tin chi tiêu
    category = fields.Selection([
        ('electricity', 'Tiền điện'),
        ('rent', 'Tiền thuê mặt bằng'),
        ('salary', 'Tiền lương nhân viên'),
        ('internet', 'Tiền internet'),
        ('maintenance', 'Bảo trì, sửa chữa'),
        ('utilities', 'Tiện ích khác'),
        ('supplies', 'Vật tư, dụng cụ'),
        ('other', 'Khác')
    ], string='Danh mục', required=True, default='other', tracking=True)
    
    amount = fields.Monetary('Số tiền', required=True, currency_field='currency_id', tracking=True)
    date = fields.Date('Ngày chi', default=fields.Date.today, required=True, tracking=True)
    
    # Trạng thái
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã xác nhận'),
        ('paid', 'Đã thanh toán'),
        ('cancelled', 'Đã hủy')
    ], string='Trạng thái', default='draft', tracking=True)
    
    # Thông tin bổ sung
    description = fields.Text('Mô tả chi tiết')
    receipt_reference = fields.Char('Số hóa đơn/chứng từ')
    payment_method = fields.Selection([
        ('cash', 'Tiền mặt'),
        ('bank_transfer', 'Chuyển khoản'),
        ('card', 'Thẻ tín dụng'),
        ('other', 'Khác')
    ], string='Phương thức thanh toán', default='cash')
    
    # Quan hệ
    employee_id = fields.Many2one('net.management.employee', 'Người chi', tracking=True)
    approved_by = fields.Many2one('res.users', 'Người duyệt', tracking=True)
    
    # Company
    company_id = fields.Many2one('res.company', string='Công ty', 
                                default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id.id)

    @api.model
    def create(self, vals):
        if vals.get('expense_code', _('New')) == _('New'):
            vals['expense_code'] = self.env['ir.sequence'].next_by_code('net.management.expense') or _('New')
        return super(NetManagementExpense, self).create(vals)

    def action_confirm(self):
        """Xác nhận khoản chi"""
        for expense in self:
            if expense.state == 'draft':
                expense.state = 'confirmed'
                expense.approved_by = self.env.user.id

    def action_pay(self):
        """Đánh dấu đã thanh toán"""
        for expense in self:
            if expense.state == 'confirmed':
                expense.state = 'paid'

    def action_cancel(self):
        """Hủy khoản chi"""
        for expense in self:
            if expense.state in ['draft', 'confirmed']:
                expense.state = 'cancelled'

    def action_draft(self):
        """Đặt lại về nháp"""
        for expense in self:
            if expense.state == 'cancelled':
                expense.state = 'draft'


class NetManagementIncome(models.Model):
    _name = 'net.management.income'
    _description = 'Quản lý thu nhập'
    _order = 'date desc, id desc'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'security.tracking.mixin']

    name = fields.Char('Tên khoản thu', required=True, tracking=True)
    income_code = fields.Char('Mã khoản thu', required=True, copy=False, 
                             default=lambda self: _('New'), tracking=True)
    
    # Thông tin thu nhập
    category = fields.Selection([
        ('computer_usage', 'Thu từ sử dụng máy tính'),
        ('service_sales', 'Thu từ bán dịch vụ'),
        ('membership_fee', 'Phí thành viên'),
        ('other_services', 'Dịch vụ khác'),
        ('investment', 'Đầu tư'),
        ('other', 'Khác')
    ], string='Danh mục', required=True, default='computer_usage', tracking=True)
    
    amount = fields.Monetary('Số tiền', required=True, currency_field='currency_id', tracking=True)
    date = fields.Date('Ngày thu', default=fields.Date.today, required=True, tracking=True)
    
    # Trạng thái
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã xác nhận'),
        ('received', 'Đã thu'),
        ('cancelled', 'Đã hủy')
    ], string='Trạng thái', default='draft', tracking=True)
    
    # Thông tin bổ sung
    description = fields.Text('Mô tả chi tiết')
    receipt_reference = fields.Char('Số hóa đơn/chứng từ')
    payment_method = fields.Selection([
        ('cash', 'Tiền mặt'),
        ('bank_transfer', 'Chuyển khoản'),
        ('card', 'Thẻ tín dụng'),
        ('other', 'Khác')
    ], string='Phương thức thanh toán', default='cash')
    
    # Quan hệ
    customer_id = fields.Many2one('net.management.customer', 'Khách hàng')
    session_id = fields.Many2one('net.management.session', 'Phiên sử dụng')
    employee_id = fields.Many2one('net.management.employee', 'Người thu', tracking=True)
    
    # Company
    company_id = fields.Many2one('res.company', string='Công ty', 
                                default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id.id)

    @api.model
    def create(self, vals):
        if vals.get('income_code', _('New')) == _('New'):
            vals['income_code'] = self.env['ir.sequence'].next_by_code('net.management.income') or _('New')
        return super(NetManagementIncome, self).create(vals)

    def action_confirm(self):
        """Xác nhận khoản thu"""
        for income in self:
            if income.state == 'draft':
                income.state = 'confirmed'

    def action_receive(self):
        """Đánh dấu đã thu"""
        for income in self:
            if income.state == 'confirmed':
                income.state = 'received'

    def action_cancel(self):
        """Hủy khoản thu"""
        for income in self:
            if income.state in ['draft', 'confirmed']:
                income.state = 'cancelled'

    def action_reset_to_draft(self):
        """Đặt lại về nháp"""
        for income in self:
            if income.state == 'cancelled':
                income.state = 'draft'


class NetManagementFinancialReport(models.Model):
    _name = 'net.management.financial.report'
    _description = 'Báo cáo tài chính'
    _order = 'date_from desc'

    name = fields.Char('Tên báo cáo', required=True)
    date_from = fields.Date('Từ ngày', required=True)
    date_to = fields.Date('Đến ngày', required=True)
    
    # Dữ liệu báo cáo
    total_income = fields.Monetary('Tổng thu', compute='_compute_financial_data', store=True)
    total_expense = fields.Monetary('Tổng chi', compute='_compute_financial_data', store=True)
    net_profit = fields.Monetary('Lợi nhuận ròng', compute='_compute_financial_data', store=True)
    profit_margin = fields.Float('Tỷ suất lợi nhuận (%)', compute='_compute_financial_data', store=True)
    
    # Chi tiết theo danh mục
    income_by_category = fields.Text('Thu nhập theo danh mục', compute='_compute_financial_data', store=True)
    expense_by_category = fields.Text('Chi tiêu theo danh mục', compute='_compute_financial_data', store=True)
    
    # Company
    company_id = fields.Many2one('res.company', string='Công ty', 
                                default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id.id)

    @api.depends('date_from', 'date_to')
    def _compute_financial_data(self):
        for report in self:
            if report.date_from and report.date_to:
                # Tính tổng thu
                incomes = self.env['net.management.income'].search([
                    ('date', '>=', report.date_from),
                    ('date', '<=', report.date_to),
                    ('state', '=', 'received')
                ])
                report.total_income = sum(incomes.mapped('amount'))
                
                # Tính tổng chi
                expenses = self.env['net.management.expense'].search([
                    ('date', '>=', report.date_from),
                    ('date', '<=', report.date_to),
                    ('state', '=', 'paid')
                ])
                report.total_expense = sum(expenses.mapped('amount'))
                
                # Tính lợi nhuận
                report.net_profit = report.total_income - report.total_expense
                
                # Tính tỷ suất lợi nhuận
                if report.total_income > 0:
                    report.profit_margin = (report.net_profit / report.total_income) * 100
                else:
                    report.profit_margin = 0.0
                
                # Chi tiết theo danh mục
                report._compute_category_details(incomes, expenses)
            else:
                report.total_income = 0.0
                report.total_expense = 0.0
                report.net_profit = 0.0
                report.profit_margin = 0.0
                report.income_by_category = ''
                report.expense_by_category = ''

    def _compute_category_details(self, incomes, expenses):
        """Tính chi tiết theo danh mục"""
        self.ensure_one()
        
        # Thu nhập theo danh mục
        income_categories = {}
        for income in incomes:
            category = dict(income._fields['category'].selection).get(income.category, income.category)
            if category not in income_categories:
                income_categories[category] = 0.0
            income_categories[category] += income.amount
        
        income_text = '\n'.join([f'{cat}: {amount:,.0f} VNĐ' for cat, amount in income_categories.items()])
        self.income_by_category = income_text
        
        # Chi tiêu theo danh mục
        expense_categories = {}
        for expense in expenses:
            category = dict(expense._fields['category'].selection).get(expense.category, expense.category)
            if category not in expense_categories:
                expense_categories[category] = 0.0
            expense_categories[category] += expense.amount
        
        expense_text = '\n'.join([f'{cat}: {amount:,.0f} VNĐ' for cat, amount in expense_categories.items()])
        self.expense_by_category = expense_text

    def action_generate_report(self):
        """Tạo báo cáo"""
        self.ensure_one()
        self._compute_financial_data()
        return True

    @api.model
    def _cron_generate_financial_reports(self):
        """
        Tự động tạo báo cáo tài chính định kỳ (hàng tháng).
        """
        today = fields.Date.today()
        # Lấy ngày đầu và cuối của tháng trước
        first_day_of_current_month = today.replace(day=1)
        last_day_of_previous_month = first_day_of_current_month - timedelta(days=1)
        first_day_of_previous_month = last_day_of_previous_month.replace(day=1)

        report_name = f"Báo cáo tài chính tháng {first_day_of_previous_month.month}/{first_day_of_previous_month.year}"

        # Kiểm tra xem báo cáo cho tháng này đã tồn tại chưa
        existing_report = self.search([
            ('date_from', '=', first_day_of_previous_month),
            ('date_to', '=', last_day_of_previous_month),
        ], limit=1)

        if not existing_report:
            self.create({
                'name': report_name,
                'date_from': first_day_of_previous_month,
                'date_to': last_day_of_previous_month,
            })
            self.env.cr.commit() # Commit để đảm bảo báo cáo được lưu
            _logger.info(f"Đã tạo báo cáo tài chính: {report_name}")
        else:
            _logger.info(f"Báo cáo tài chính cho tháng {first_day_of_previous_month.month}/{first_day_of_previous_month.year} đã tồn tại.")
