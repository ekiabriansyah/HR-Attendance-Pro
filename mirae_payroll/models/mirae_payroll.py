
from odoo import models, fields, api, _

class MiraePayroll(models.Model):
    _name = 'mirae.payroll'
    _rec_name = 'pay_id'

    employee_id = fields.Many2one('hr.employee')
    department_id = fields.Many2one(related="employee_id.department_id", store=True)
    start = fields.Date()
    end = fields.Date()

    check_in = fields.Datetime("Check In")
    check_out = fields.Datetime("Check Out")

    punishment = fields.Float()
    meal = fields.Float()
    transport = fields.Float()
    balance_hours = fields.Float()
    balance = fields.Float(compute="_compute_balance", store=True)
    pay_id = fields.Many2one('mirae.payroll.run', ondelete='cascade')

    @api.depends("meal", "transport", "punishment")
    def _compute_balance(self):
        for rec in self:
            rec.balance = rec.meal + rec.transport - (rec.punishment)
