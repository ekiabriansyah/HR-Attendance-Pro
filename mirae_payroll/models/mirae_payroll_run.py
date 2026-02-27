
from odoo import models, fields, api, _

class MiraePayrollRun(models.Model):
    _name = 'mirae.payroll.run'

    name = fields.Char()
    from_date = fields.Date()
    to_date = fields.Date()
    pay_ids = fields.One2many('mirae.payroll', 'pay_id', string="Batch Pay")
    # pay_summary_ids = fields.One2many('mirae.payroll.summary', 'pay_id', string="Batch Pay summary")

    # def compute_summary(self):
    #     mp = self.env['mirae.payroll'].search([])
    #     mirae_summary = self.env['mirae.payroll.summary']
    #     if self.pay_ids:
    #         mps = self.env['mirae.payroll.summary'].search([('start', '=', self.from_date), ('end', '=', self.to_date)])
    #         if not mps:
    #             for rec in self.pay_ids.employee_id:
    #                 meal = sum(ml.meal for ml in mp if ml.employee_id.id == rec.id)
    #                 transport = sum(ml.transport for ml in mp if ml.employee_id.id == rec.id)
    #                 punishment = sum(ml.punishment for ml in mp if ml.employee_id.id == rec.id)
    #                 mirae_summary.create({
    #                     'employee_id': rec.id,
    #                     'tot_meal': meal,
    #                     'tot_punishment':punishment,
    #                     'tot_transport': transport,
    #                     'start': self.from_date,
    #                     'end': self.to_date,
    #                 })
    #             mps = self.env['mirae.payroll.summary'].search([('start', '=', self.from_date), ('end', '=', self.to_date)])
    #             self.write({
    #                 'pay_summary_ids': mps.ids
    #             })
    #         else:
    #             print("UDAH DI COMPUTEEEs")
    #             pass