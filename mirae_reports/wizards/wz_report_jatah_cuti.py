from datetime import datetime

from odoo import api, fields, models


class WzReportingJatahCuti(models.TransientModel):
    _name = 'wz.reporting.jatah.cuti'
    _description = 'Wizard Jatah Cuti'

    # def _default_year(self):
    #     year = int(datetime.now().strftime('%Y'))
    #     return year

    def _employee(self):
        domain = []
        employee = self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1).id
        if not self.env.user.has_group('hr_holidays.group_hr_holidays_user'):
            domain = [('id', '=', employee)]
        return domain

    def _hide_or_not(self):
        hide = True
        if self.env.user.has_group('hr_holidays.group_hr_holidays_user'):
            hide = False
        return hide

    employee_ids = fields.Many2many(comodel_name='hr.employee', string="Employee", domain=_employee)
    status_jatah = fields.Selection([('s', 'Semua'), ('l', 'Lebih'), ('k', 'Kurang')], default='s', required=True)
    all_employee = fields.Boolean(string='All Employee', default=False)
    from_date = fields.Date("From Date")
    to_date = fields.Date("To Date")
    type_print = fields.Selection([('pdf', 'PDF'), ('xlsx', 'XLSX')], default="pdf")
    hide = fields.Boolean(default=_hide_or_not)

    @api.onchange('status_jatah')
    def _onchange_status_jatah(self):
        self.all_employee = True if self.status_jatah in ['l', 'k'] else False

    @api.onchange('all_employee')
    def _onchange_all_product(self):
        if self.all_employee:
            employee_ids = self.env['hr.employee'].search([('staff', '=', True), ('id', '!=', 1)]).ids
            self.employee_ids = [(6, 0, employee_ids)]
        else:
            self.employee_ids = False

    def generate_pdf(self):
        active_ids = self.env.context.get('active_ids', [])
        datas = {
            'ids': active_ids,
            'model': self._name,
            'form': self.read()[0]
        }
        return self.env.ref('mirae_reports.jatah_cuti_report_action').report_action([], data=datas)

    def generate_detail_xls(self):
        active_ids = self.env.context.get('active_ids', [])
        data_detail = {
            'ids': active_ids,
            'model': self._name,
            'form': self.read()[0]
        }
        return self.env.ref('mirae_reports.action_report_jatah_cuti_xlsx').report_action([], data=data_detail)
