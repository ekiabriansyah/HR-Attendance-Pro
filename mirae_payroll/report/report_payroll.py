from odoo import _, api, fields, models
from datetime import datetime, timedelta

class ReportPayrollBatch(models.AbstractModel):
    _name = 'report.mirae_payroll.report_payroll_batch_report'

    @api.model
    def _get_report_values(self, docids, data=None):
        pay_id = data['form']['payroll_id'][0]
        pay_name = data['form']['payroll_id'][1]
        obj_mp = self.env['mirae.payroll'].sudo()
        payroll = obj_mp.search([('pay_id', '=', pay_id)], order="employee_id asc")
        employee = payroll.mapped("employee_id")
        
        meal = sum(payroll.mapped("meal"))
        punishment = sum(payroll.mapped("punishment"))
        transport = sum(payroll.mapped("transport"))
        bersih = transport + meal - (punishment)

        return{
            'payroll': payroll,
            'pay_periode':pay_name,
            'meal': meal,
            'punishment': punishment,
            'transport': transport,
            'bersih': bersih,
            'employee': employee
        }