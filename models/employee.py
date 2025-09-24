# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class NetManagementEmployee(models.Model):
    _name = 'net.management.employee'
    _description = 'Quản lý nhân viên tiệm net'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'security.tracking.mixin']

    name = fields.Char('Họ và tên', required=True, tracking=True)
    employee_code = fields.Char('Mã nhân viên', required=True, copy=False, 
                               default=lambda self: _('New'), tracking=True)
    phone = fields.Char('Số điện thoại', tracking=True)
    email = fields.Char('Email', tracking=True)
    id_card = fields.Char('CMND/CCCD', tracking=True)
    birth_date = fields.Date('Ngày sinh')
    gender = fields.Selection([
        ('male', 'Nam'),
        ('female', 'Nữ')
    ], string='Giới tính', default='male')
    
    # Thông tin công việc
    position = fields.Selection([
        ('manager', 'Quản lý'),
        ('cashier', 'Thu ngân'),
        ('technician', 'Kỹ thuật viên'),
        ('staff', 'Nhân viên')
    ], string='Chức vụ', required=True, default='staff', tracking=True)
    
    department = fields.Selection([
        ('management', 'Quản lý'),
        ('front_office', 'Tiền sảnh'),
        ('technical', 'Kỹ thuật'),
        ('accounting', 'Kế toán')
    ], string='Phòng ban', required=True, default='front_office')
    
    # Trạng thái
    state = fields.Selection([
        ('active', 'Đang làm việc'),
        ('inactive', 'Tạm nghỉ'),
        ('resigned', 'Đã nghỉ việc')
    ], string='Trạng thái', default='active', tracking=True)
    
    # Thông tin lương
    basic_salary = fields.Monetary('Lương cơ bản', currency_field='currency_id', tracking=True, groups='quan_li_tiem_net.group_ql_tiem_net_manager')
    allowance = fields.Monetary('Phụ cấp', currency_field='currency_id', default=0.0, groups='quan_li_tiem_net.group_ql_tiem_net_manager')
    total_salary = fields.Monetary('Tổng lương', compute='_compute_total_salary', store=True, groups='quan_li_tiem_net.group_ql_tiem_net_manager')
    
    # Thông tin làm việc
    hire_date = fields.Date('Ngày vào làm', default=fields.Date.today, tracking=True)
    contract_end_date = fields.Date('Ngày hết hạn hợp đồng')
    working_hours_per_day = fields.Float('Số giờ làm việc/ngày', default=8.0)
    
    # Quan hệ
    user_id = fields.Many2one('res.users', 'Tài khoản hệ thống')
    session_ids = fields.One2many('net.management.session', 'employee_id', 'Phiên xử lý')
    attendance_ids = fields.One2many('net.management.attendance', 'employee_id', 'Lịch sử chấm công')
    
    # Thông tin bổ sung
    address = fields.Text('Địa chỉ')
    emergency_contact = fields.Char('Liên hệ khẩn cấp')
    notes = fields.Text('Ghi chú')

    # Chấm công hôm nay
    today_attendance_id = fields.Many2one('net.management.attendance', compute='_compute_today_attendance', store=False)
    today_check_in = fields.Datetime('Giờ vào hôm nay', compute='_compute_today_attendance', store=False)
    today_check_out = fields.Datetime('Giờ ra hôm nay', compute='_compute_today_attendance', store=False)
    attendance_status = fields.Selection([
        ('checked_in', 'Đã chấm công vào'),
        ('checked_out', 'Đã chấm công ra'),
        ('absent', 'Vắng mặt'),
        ('late', 'Đi muộn'),
        ('early_leave', 'Về sớm'),
        ('no_record', 'Chưa có bản ghi'),
    ], string='Trạng thái chấm công', compute='_compute_today_attendance', store=False)
    
    # Company
    company_id = fields.Many2one('res.company', string='Công ty', 
                                default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id.id)

    @api.depends('attendance_ids')
    def _compute_today_attendance(self):
        for employee in self:
            today = fields.Date.today()
            attendance = self.env['net.management.attendance'].search([
                ('employee_id', '=', employee.id),
                ('date', '=', today)
            ], limit=1)
            employee.today_attendance_id = attendance.id
            employee.today_check_in = attendance.check_in
            employee.today_check_out = attendance.check_out
            employee.attendance_status = attendance.state if attendance else 'no_record'

    def action_employee_check_in(self):
        self.ensure_one()
        today = fields.Date.today()
        attendance = self.env['net.management.attendance'].search([
            ('employee_id', '=', self.id),
            ('date', '=', today)
        ], limit=1)
        if not attendance:
            attendance = self.env['net.management.attendance'].create({
                'employee_id': self.id,
                'date': today,
            })
        attendance.action_check_in()
        self.env['net.management.security.log'].log_activity(
            action=f'Employee {self.name} checked in.',
            model_name=self._name,
            record_id=self.id,
            record_name=self.name,
            action_type='system_event',
            severity='low',
            user_id=self.user_id.id if self.user_id else self.env.user.id
        )
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Thành công'),
                'message': _('Đã chấm công vào cho %s!') % self.name,
                'type': 'success',
            }
        }

    def action_employee_check_out(self):
        self.ensure_one()
        today = fields.Date.today()
        attendance = self.env['net.management.attendance'].search([
            ('employee_id', '=', self.id),
            ('date', '=', today)
        ], limit=1)
        if not attendance:
            raise ValidationError(_('Chưa có bản ghi chấm công vào cho ngày hôm nay.'))
        attendance.action_check_out()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Thành công'),
                'message': _('Đã chấm công ra cho %s!') % self.name,
                'type': 'success',
            }
        }

    @api.model
    def create(self, vals):
        if vals.get('employee_code', _('New')) == _('New'):
            vals['employee_code'] = self.env['ir.sequence'].next_by_code('net.management.employee') or _('New')
        return super(NetManagementEmployee, self).create(vals)

    @api.depends('basic_salary', 'allowance')
    def _compute_total_salary(self):
        for employee in self:
            employee.total_salary = (employee.basic_salary or 0.0) + (employee.allowance or 0.0)

    def action_activate(self):
        """Kích hoạt nhân viên"""
        for employee in self:
            if employee.state in ('inactive', 'resigned'):
                employee.state = 'active'
            else:
                raise ValidationError(_('Nhân viên đã ở trạng thái hoạt động hoặc không thể kích hoạt từ trạng thái hiện tại.'))
        return True
    def action_deactivate(self):
        """Tạm nghỉ nhân viên"""
        for employee in self:
            if employee.state == 'active':
                employee.state = 'inactive'
            else:
                raise ValidationError(_('Chỉ có thể tạm nghỉ nhân viên đang hoạt động.'))
        return True
    def action_resign(self):
        """Nhân viên nghỉ việc"""
        for employee in self:
            if employee.state in ('active', 'inactive'):
                employee.state = 'resigned'
            else:
                raise ValidationError(_('Nhân viên đã nghỉ việc hoặc không thể chuyển sang trạng thái nghỉ việc từ trạng thái hiện tại.'))
        return True

    def action_view_sessions(self):
        """Xem phiên xử lý của nhân viên"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Phiên xử lý của %s' % self.name,
            'res_model': 'net.management.session',
            'view_mode': 'list,form',
            'domain': [('employee_id', '=', self.id)],
            'target': 'current',
        }

    def action_view_attendance(self):
        """Xem lịch sử chấm công"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Lịch sử chấm công của %s' % self.name,
            'res_model': 'net.management.attendance',
            'view_mode': 'list,form',
            'domain': [('employee_id', '=', self.id)],
            'target': 'current',
        }

    def action_create_user_account(self):
        """Tạo tài khoản hệ thống cho nhân viên"""
        self.ensure_one()
        if self.user_id:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Thông báo'),
                    'message': _('Nhân viên này đã có tài khoản hệ thống!'),
                    'type': 'warning',
                }
            }
        
        # Tạo user mới
        user_vals = {
            'name': self.name,
            'login': self.employee_code.lower(),
            'email': self.email or '%s@company.com' % self.employee_code.lower(),
            'password': '1234',  # Mật khẩu mặc định
        }
        
        user = self.env['res.users'].create(user_vals)
        self.user_id = user.id

        # Gán nhóm quyền dựa trên chức vụ
        group_xml_id_map = {
            'manager': 'quan_li_tiem_net.group_ql_tiem_net_manager',
            'cashier': 'quan_li_tiem_net.group_ql_tiem_net_cashier',
            'technician': 'quan_li_tiem_net.group_ql_tiem_net_technician',
            'staff': 'quan_li_tiem_net.group_ql_tiem_net_user', # Assuming 'staff' maps to general user
        }
        
        group_xml_id = group_xml_id_map.get(self.position)
        if group_xml_id:
            group = self.env.ref(group_xml_id, raise_if_not_found=False)
            if group:
                user.write({'groups_id': [(4, group.id)]})
            else:
                # Log an error or notify if group not found
                self.env['net.management.security.log'].log_activity(
                    action=f'Failed to assign security group for employee {self.name}.',
                    model_name=self._name,
                    record_id=self.id,
                    record_name=self.name,
                    action_type='system_event',
                    severity='high'
                )
        else:
            # Log an error or notify if position not mapped
            self.env['net.management.security.log'].log_activity(
                action=f"No security group mapping found for employee {self.name}'s position.",
                model_name=self._name,
                record_id=self.id,
                record_name=self.name,
                action_type='system_event',
                            severity='high'
                            )        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Thành công'),
                'message': _('Đã tạo tài khoản cho nhân viên %s!') % self.name,
                'type': 'success',
            }
        }


class NetManagementAttendance(models.Model):
    _name = 'net.management.attendance'
    _description = 'Chấm công nhân viên'
    _order = 'date desc, check_in desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    employee_id = fields.Many2one('net.management.employee', 'Nhân viên', required=True, tracking=True)
    date = fields.Date('Ngày', default=fields.Date.today, required=True, tracking=True)
    check_in = fields.Datetime('Giờ vào', tracking=True)
    expected_check_in = fields.Datetime('Giờ vào dự kiến', tracking=True)
    check_out = fields.Datetime('Giờ ra', tracking=True)
    expected_check_out = fields.Datetime('Giờ ra dự kiến', tracking=True)
    
    # Tính toán
    working_hours = fields.Float('Số giờ làm việc', compute='_compute_working_hours', store=True)
    overtime_hours = fields.Float('Số giờ làm thêm', compute='_compute_overtime_hours', store=True)
    
    # Trạng thái
    state = fields.Selection([
        ('present', 'Có mặt'),
        ('absent', 'Vắng mặt'),
        ('late', 'Đi muộn'),
        ('early_leave', 'Về sớm'),
        ('late_early_leave', 'Đi muộn và về sớm')
    ], string='Trạng thái', compute='_compute_state', store=True)
    
    # Ghi chú
    notes = fields.Text('Ghi chú')
    company_id = fields.Many2one('res.company', string='Công ty', 
                                default=lambda self: self.env.company)

    @api.depends('check_in', 'check_out')
    def _compute_working_hours(self):
        for attendance in self:
            if attendance.check_in and attendance.check_out:
                delta = attendance.check_out - attendance.check_in
                attendance.working_hours = delta.total_seconds() / 3600.0
            else:
                attendance.working_hours = 0.0

    @api.depends('working_hours', 'employee_id.working_hours_per_day')
    def _compute_overtime_hours(self):
        for attendance in self:
            standard_hours = attendance.employee_id.working_hours_per_day or 8.0
            if attendance.working_hours > standard_hours:
                attendance.overtime_hours = attendance.working_hours - standard_hours
            else:
                attendance.overtime_hours = 0.0

    @api.depends('check_in', 'check_out', 'working_hours', 'expected_check_in', 'expected_check_out')
    def _compute_state(self):
        for attendance in self:
            if not attendance.check_in:
                attendance.state = 'absent'
                continue

            # Default expected times if not set on the attendance record
            # Assuming a standard 8 AM to 5 PM workday if not specified
            # Convert date to datetime for comparison
            attendance_date = fields.Datetime.from_string(str(attendance.date))

            expected_check_in_dt = attendance.expected_check_in or attendance_date.replace(hour=8, minute=0, second=0)
            expected_check_out_dt = attendance.expected_check_out or attendance_date.replace(hour=17, minute=0, second=0)

            is_late = False
            is_early_leave = False

            if attendance.check_in and attendance.check_in > expected_check_in_dt:
                is_late = True

            if attendance.check_out and attendance.check_out < expected_check_out_dt:
                is_early_leave = True

            if is_late and is_early_leave:
                attendance.state = 'late_early_leave'
            elif is_late:
                attendance.state = 'late'
            elif is_early_leave:
                attendance.state = 'early_leave'
            else:
                attendance.state = 'present'

    def action_check_in(self):
        """Chấm công vào"""
        self.ensure_one()
        if not self.check_in:
            self.check_in = fields.Datetime.now()
            self._compute_working_hours()
            self._compute_overtime_hours()
            self._compute_state()

    def action_check_out(self):
        """Chấm công ra"""
        self.ensure_one()
        if not self.check_out:
            self.check_out = fields.Datetime.now()
            self._compute_working_hours()
            self._compute_overtime_hours()
            self._compute_state()

    @api.model
    def create_daily_attendance(self):
        """Tạo bản ghi chấm công hàng ngày cho tất cả nhân viên"""
        today = fields.Date.today()
        employees = self.env['net.management.employee'].search([('state', '=', 'active')])
        
        for employee in employees:
            # Kiểm tra xem đã có bản ghi chấm công cho ngày hôm nay chưa
            existing = self.search([
                ('employee_id', '=', employee.id),
                ('date', '=', today)
            ], limit=1)
            
            if not existing:
                self.create({
                    'employee_id': employee.id,
                    'date': today,
                })
        
        return True
