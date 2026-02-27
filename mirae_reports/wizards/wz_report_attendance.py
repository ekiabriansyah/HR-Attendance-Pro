from odoo import models, fields, api, _
from datetime import date, datetime, timedelta
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError

class WzReportingAttendanceDetail(models.TransientModel):
    _name = 'wz.reporting.attendance'
    _description = 'Wizard Attendance'

    def _get_selection(self):
        department_list = self.env['hr.department'].search([('active', '=', True)])
        selection = [('all', 'All Department')]
        if department_list:
            for rec in department_list:
                selection += [('%s' % rec.id, '%s' % rec.name)]
        else:
            selection = [('all', 'All Department')]
        return selection

    date_from = fields.Date("From Date")
    date_to = fields.Date("To Date")
    type_report = fields.Selection([('attendance', 'Attendance'), ('employee', 'Employee')])
    employee_ids = fields.Many2many(comodel_name='hr.employee', string="Employee")
    staff = fields.Selection([('staff', 'Staff'), ('non_staff', 'Non Staff'), ('all', 'All')],
                             required=True, default="all")
    all_employee = fields.Boolean(string='All Employee')
    departmant_id = fields.Selection(_get_selection, string="Departmant", default="all")
    report_type = fields.Selection([('detail', 'Detail'), ('summary', 'Summary')], default="detail")
    
    @api.onchange('all_employee', 'staff', 'departmant_id')
    def _onchange_all_product(self):
        if self.all_employee and self.staff == 'staff':
            if self.departmant_id != 'all':
                employee_ids = self.env['hr.employee'].search([('staff', '=', True), ('id', '!=', 1), ('department_id', '=', int(self.departmant_id))]).ids
            elif self.departmant_id == 'all' or not self.departmant_id:
                employee_ids = self.env['hr.employee'].search([('staff', '=', True), ('id', '!=', 1)]).ids
            self.employee_ids = [(6,0, employee_ids)]
        elif self.all_employee and self.staff == 'non_staff':
            employee_ids = self.env['hr.employee'].search([('staff', '=', False), ('id', '!=', 1)]).ids
            self.employee_ids = [(6,0, employee_ids)]
        elif self.all_employee and self.staff == 'all':
            if self.departmant_id != 'all':
                employee_ids = self.env['hr.employee'].search([('id', '!=', 1), ('department_id', '=', int(self.departmant_id))]).ids
            elif self.departmant_id == 'all' or not self.departmant_id:
                employee_ids = self.env['hr.employee'].search([('id', '!=', 1)]).ids
            self.employee_ids = [(6,0, employee_ids)]
        else:
            self.employee_ids = False

    def _get_report_base_filename(self):
        # self.ensure_one()
        return 'Attendance Periode-%s' % (self.date_from) % '-%s' % (self.date_to)
    
    def generate_pdf(self):
        if self.type_report == 'attendance':
            if self.date_from > self.date_to:
                raise ValidationError(_("Invalid Date !! End date should be greater than the start date"))
            else:
                active_ids = self.env.context.get('active_ids', [])
                datas = {
                    'ids': active_ids,
                    'model': self._name,
                    'form': self.read()[0]
                }
                return self.env.ref('mirae_reports.attendance_employee_report_action').report_action([], data=datas)
        elif self.type_report == 'employee':
            active_ids = self.env.context.get('active_ids', [])
            datas = {
                'ids': active_ids,
                'model': self._name,
                'form': self.read()[0]
            }
            return self.env.ref('mirae_reports.rekap_employee_report_action').report_action([], data=datas)
    
    def generate_detail_xls(self):
        if self.type_report == 'attendance':
            if self.date_from > self.date_to:
                raise ValidationError(_("Invalid Date !! End date should be greater than the start date"))
            active_ids = self.env.context.get('active_ids', [])
            data_detail = {
                    'ids': active_ids,
                    'model': self._name,
                    'form': self.read()[0]
                }
            return self.env.ref('mirae_reports.action_report_attendance_detail_xlsx').report_action([], data=data_detail)
        elif self.type_report == 'employee':
            if self.date_from > self.date_to:
                raise ValidationError(_("Invalid Date !! End date should be greater than the start date"))
            active_ids = self.env.context.get('active_ids', [])
            data_detail = {
                    'ids': active_ids,
                    'model': self._name,
                    'form': self.read()[0]
                }
            return self.env.ref('mirae_reports.action_report_attendance_detail_xlsx').report_action([], data=data_detail)