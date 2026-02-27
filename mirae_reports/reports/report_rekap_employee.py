from odoo import api, fields, models, _
from odoo.exceptions import UserError

class RekapEmployeeReport(models.AbstractModel):
    _name = 'report.mirae_reports.rekap_employee_report'
    _description = 'Report Rekap Employee'

    @api.model
    def _get_report_values(self, docids, data=None):
        departmant_id = data['form']['departmant_id']
        employee_ids = data['form']['employee_ids']
        obj_department = self.env['hr.department'].sudo()
        department = obj_department.search([])
        employee_obj = self.env['hr.employee'].sudo()
        # employee = self.env['hr.employee'].search([('active', '=', True), ('id', 'in', employee_ids)])
        if departmant_id and departmant_id != 'all' and employee_ids:
            emp = employee_obj.search([('active', '=', True), ('id', 'in', employee_ids), ('department_id', '=', int(departmant_id))])
            department = obj_department.search([('id', '=', int(departmant_id))])
        elif (departmant_id == 'all' or not departmant_id) and employee_ids:
            emp = employee_obj.search([('active', '=', True), ('id', 'in', employee_ids)])
        return{
            'department': department,
            'employee' : emp,
            # 'emp' : emp
        }