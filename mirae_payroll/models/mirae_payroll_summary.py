
from odoo import models, fields, api, _

class MiraePayrollsummary(models.Model):
    _name = 'mirae.payroll.summary'
    _rec_name = 'pay_id'

    employee_id = fields.Many2one('hr.employee')
    start = fields.Date()
    end = fields.Date()
    tot_punishment = fields.Float()
    tot_meal = fields.Float()
    tot_transport = fields.Float()
    pay_id = fields.Many2one('mirae.payroll.run')