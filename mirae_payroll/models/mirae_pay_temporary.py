
from odoo import models, fields, api, _
import math

class MiraePayTemporary(models.Model):
    _name = 'mirae.pay.temporary'
    # _order = 'check_in, check_out asc'

    start = fields.Date()
    end = fields.Date()
    employee_id = fields.Many2one('hr.employee')
    check_in = fields.Datetime()
    check_out = fields.Datetime()
    balance_hours = fields.Float()
    punishment = fields.Float(compute='_get_punish', store=True)
    meal = fields.Float()
    transport = fields.Float()
    money_balance = fields.Float(compute='_compute_balance', store=True)

    # @api.depends('balance_hours')
    # def _get_money(self):
    #     for rec in self:
    #         rec.money_balance = rec.meal + rec.transport - (rec.punishment)
    #         punis = rec.money_balance
    #         balance = punis
    #         if not isinstance(rec.id, models.NewId):
    #             for cord in self.search([('id', '<', rec.id), ('employee_id', '=', rec.employee_id.id)]):
    #                 if cord:
    #                     balance = cord.money_balance + rec.meal + rec.transport - (rec.punishment)
    #         rec.money_balance = balance

    @api.depends("meal", "transport", "punishment")
    def _compute_balance(self):
        for rec in self:
            rec.money_balance = rec.meal + rec.transport - (rec.punishment)
    
    @api.depends('balance_hours')
    def _get_punish(self):
        punishment = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.punishment')
        punis = float(punishment)
        balance_hours = 0
        for rec in self.search([('balance_hours', '<', -0.10 )]):
            balance = round(rec.balance_hours, 2)
            if balance < -0.10 and balance > -1.10:
                balance_hours = 1
            elif balance < -1.10 and balance > -2.10:
                balance_hours = 2
            elif balance < -2.10 and balance > -3.10:
                balance_hours = 3
            elif balance < -3.10 and balance > -4.10:
                balance_hours = 4
            elif balance < -4.10 and balance > -5.10:
                balance_hours = 5
            elif balance < -5.10 and balance > -6.10:
                balance_hours = 6
            elif balance < -6.10 and balance > -7.10:
                balance_hours = 7
            elif balance < -7.10 and balance > -8.10:
                balance_hours = 8
            # balance_hours = math.floor(rec.balance_hours) * -1
            if balance_hours == 1:
                rec.punishment = punis * 1
            elif balance_hours == 2:
                rec.punishment = punis * 2
            elif balance_hours == 3:
                rec.punishment = punis * 3
            elif balance_hours == 4:
                rec.punishment = punis * 4
            elif balance_hours == 5:
                rec.punishment = punis * 5
            elif balance_hours == 6:
                rec.punishment = punis * 6
            elif balance_hours == 7:
                rec.punishment = punis * 7