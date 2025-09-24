# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)


class NetManagementSecurityLog(models.Model):
    _name = 'net.management.security.log'
    _description = 'Ghi log hoạt động hệ thống'
    _order = 'create_date desc'
    _rec_name = 'action'

    # Thông tin hoạt động
    action = fields.Char('Hành động', required=True)
    model_name = fields.Char('Tên model', required=True)
    record_id = fields.Integer('ID bản ghi')
    record_name = fields.Char('Tên bản ghi')
    
    # Thông tin người thực hiện
    user_id = fields.Many2one('res.users', 'Người thực hiện', required=True)
    employee_id = fields.Many2one('net.management.employee', 'Nhân viên')
    ip_address = fields.Char('Địa chỉ IP')
    
    # Chi tiết hoạt động
    action_type = fields.Selection([
        ('create', 'Tạo mới'),
        ('write', 'Cập nhật'),
        ('unlink', 'Xóa'),
        ('read', 'Xem'),
        ('login', 'Đăng nhập'),
        ('logout', 'Đăng xuất'),
        ('export', 'Xuất dữ liệu'),
        ('import', 'Nhập dữ liệu'),
        ('other', 'Khác')
    ], string='Loại hành động', required=True, default='other')
    
    # Dữ liệu thay đổi
    old_values = fields.Text('Giá trị cũ')
    new_values = fields.Text('Giá trị mới')
    changes_summary = fields.Text('Tóm tắt thay đổi')
    
    # Trạng thái
    severity = fields.Selection([
        ('low', 'Thấp'),
        ('medium', 'Trung bình'),
        ('high', 'Cao'),
        ('critical', 'Quan trọng')
    ], string='Mức độ quan trọng', default='low')
    
    # Company
    company_id = fields.Many2one('res.company', string='Công ty', 
                                default=lambda self: self.env.company)

    @api.model
    def log_activity(self, action, model_name, record_id=None, record_name=None, 
                    action_type='other', old_values=None, new_values=None, 
                    severity='low', ip_address=None, user_id=None):
        """Ghi log hoạt động"""
        try:
            # Tạo bản ghi log
            log_vals = {
                'action': action,
                'model_name': model_name,
                'record_id': record_id,
                'record_name': record_name,
                'action_type': action_type,
                'user_id': user_id or self.env.user.id,
                'employee_id': self._get_employee_id(user_id),
                'ip_address': ip_address or self._get_ip_address(),
                'old_values': old_values,
                'new_values': new_values,
                'severity': severity,
                'changes_summary': self._generate_changes_summary(old_values, new_values)
            }
            
            self.create(log_vals)
            
            # Ghi log vào hệ thống Odoo
            _logger.info('Security Log: %s - %s - %s - User: %s', 
                        action, model_name, record_name or record_id, self.env['res.users'].browse(user_id or self.env.user.id).name)
            
        except Exception as e:
            _logger.error('Error creating security log: %s', str(e))

    def _get_employee_id(self, user_id=None):
        """Lấy ID nhân viên từ user hiện tại"""
        try:
            uid = user_id or self.env.user.id
            employee = self.env['net.management.employee'].search([
                ('user_id', '=', uid)
            ], limit=1)
            return employee.id if employee else False
        except:
            return False

    def _get_ip_address(self):
        """Lấy địa chỉ IP (cần cấu hình proxy để hoạt động chính xác)"""
        try:
            # Trong môi trường production, cần cấu hình proxy để lấy IP thực
            return self.env.context.get('ip_address', 'Unknown')
        except:
            return 'Unknown'

    def _generate_changes_summary(self, old_values, new_values):
        """Tạo tóm tắt thay đổi"""
        if not old_values and not new_values:
            return ''
        
        summary = []
        if old_values:
            summary.append('Giá trị cũ: %s' % old_values)
        if new_values:
            summary.append('Giá trị mới: %s' % new_values)
        
        return ' | '.join(summary)

    def action_view_details(self):
        """Xem chi tiết log"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Chi tiết log bảo mật',
            'res_model': 'net.management.security.log',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'current',
        }

    def action_export_logs(self):
        """Xuất logs"""
        self.ensure_one()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Thông báo'),
                'message': _('Tính năng xuất logs sẽ được phát triển sau!'),
                'type': 'info',
            }
        }


class NetManagementAccessControl(models.Model):
    _name = 'net.management.access.control'
    _description = 'Kiểm soát quyền truy cập'
    _order = 'name'

    name = fields.Char('Tên quyền', required=True)
    code = fields.Char('Mã quyền', required=True, copy=False)
    
    # Phạm vi quyền
    model_name = fields.Char('Model áp dụng')
    field_name = fields.Char('Trường áp dụng')
    
    # Loại quyền
    permission_type = fields.Selection([
        ('read', 'Đọc'),
        ('write', 'Ghi'),
        ('create', 'Tạo mới'),
        ('delete', 'Xóa'),
        ('export', 'Xuất dữ liệu'),
        ('import', 'Nhập dữ liệu'),
        ('admin', 'Quản trị')
    ], string='Loại quyền', required=True, default='read')
    
    # Mô tả
    description = fields.Text('Mô tả')
    is_active = fields.Boolean('Kích hoạt', default=True)
    
    # Company
    company_id = fields.Many2one('res.company', string='Công ty', 
                                default=lambda self: self.env.company)

    _sql_constraints = [
        ('unique_code', 'unique(code)', 'Mã quyền phải là duy nhất!')
    ]

    def action_test_permission(self):
        """Kiểm tra quyền"""
        self.ensure_one()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Thông báo'),
                'message': _('Quyền: %s - %s') % (self.name, self.permission_type),
                'type': 'info',
            }
        }


class NetManagementSecurityPolicy(models.Model):
    _name = 'net.management.security.policy'
    _description = 'Chính sách bảo mật'
    _order = 'name'

    name = fields.Char('Tên chính sách', required=True)
    policy_type = fields.Selection([
        ('password', 'Chính sách mật khẩu'),
        ('session', 'Chính sách phiên làm việc'),
        ('access', 'Chính sách truy cập'),
        ('audit', 'Chính sách kiểm toán'),
        ('other', 'Khác')
    ], string='Loại chính sách', required=True, default='password')
    
    # Cấu hình chính sách
    is_enabled = fields.Boolean('Kích hoạt', default=True)
    policy_config = fields.Text('Cấu hình chính sách')
    
    # Mô tả
    description = fields.Text('Mô tả')
    
    # Company
    company_id = fields.Many2one('res.company', string='Công ty', 
                                default=lambda self: self.env.company)

    def action_enable_policy(self):
        """Kích hoạt chính sách"""
        for policy in self:
            policy.is_enabled = True

    def action_disable_policy(self):
        """Vô hiệu hóa chính sách"""
        for policy in self:
            policy.is_enabled = False

    def action_test_policy(self):
        """Kiểm tra chính sách"""
        self.ensure_one()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Thông báo'),
                'message': _('Chính sách: %s - %s') % (self.name, 'Đang hoạt động' if self.is_enabled else 'Đã vô hiệu hóa'),
                'type': 'info',
            }
        }


# Mixin để thêm tracking cho các model khác
class SecurityTrackingMixin(models.AbstractModel):
    _name = 'security.tracking.mixin'
    _description = 'Mixin để theo dõi thay đổi'

    def write(self, vals):
        """Ghi đè write để log thay đổi"""
        # Lưu giá trị cũ
        old_values = {}
        for field in vals:
            if field in self._fields:
                old_values[field] = self.mapped(field)
        
        # Gọi write gốc
        result = super(SecurityTrackingMixin, self).write(vals)
        
        # Log thay đổi
        for record in self:
            self.env['net.management.security.log'].log_activity(
                action='Cập nhật %s' % record._name,
                model_name=record._name,
                record_id=record.id,
                record_name=getattr(record, 'name', str(record.id)),
                action_type='write',
                old_values=str(old_values),
                new_values=str(vals),
                severity='medium'
            )
        
        return result

    @api.model
    def create(self, vals):
        """Ghi đè create để log"""
        # Gọi create gốc
        record = super(SecurityTrackingMixin, self).create(vals)
        
        # Log tạo mới
        self.env['net.management.security.log'].log_activity(
            action='Tạo mới %s' % record._name,
            model_name=record._name,
            record_id=record.id,
            record_name=getattr(record, 'name', str(record.id)),
            action_type='create',
            new_values=str(vals),
            severity='low'
        )
        
        return record

    def unlink(self):
        """Ghi đè unlink để log"""
        # Lưu thông tin trước khi xóa
        records_info = []
        for record in self:
            records_info.append({
                'id': record.id,
                'name': getattr(record, 'name', str(record.id)),
                'model': record._name
            })
        
        # Gọi unlink gốc
        result = super(SecurityTrackingMixin, self).unlink()
        
        # Log xóa
        for info in records_info:
            self.env['net.management.security.log'].log_activity(
                action='Xóa %s' % info['model'],
                model_name=info['model'],
                record_id=info['id'],
                record_name=info['name'],
                action_type='unlink',
                severity='high'
            )
        
        return result
