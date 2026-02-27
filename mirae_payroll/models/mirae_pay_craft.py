# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class MiraePayCraft(models.Model):
    _name = 'mirae.pay.craft'

    employee_id = fields.Many2one('hr.employee', string="Employee")
    name = fields.Selection([('1', 'January'), ('2', 'February'),
                             ('3', 'March'), ('4', 'April'), ('5', 'May'),
                             ('6', 'June'), ('7', 'July'), ('8', 'August'),
                             ('9', 'September'), ('10', 'October'),
                             ('11', 'November'), ('12', 'December')],
                            string="Period", required=True)
    date_from = fields.Date("Date From")
    date_to = fields.Date("Date To")
    nominal = fields.Float()
    pay_reward_id = fields.Many2one('mirae.rewards.run', ondelete='cascade')

    @api.constrains('date_to')
    def _check_date(self):
        for line in self:
            if line.date_from > line.date_to:
                raise ValidationError(_("Date To should be greater than the Date From!"))

    @api.onchange('pay_reward_id')
    def _onchange_pay_reward_id(self):
        self.date_from = self.pay_reward_id.date_from
        self.date_to = self.pay_reward_id.date_to


class MiraePayReward(models.Model):
    _name = 'mirae.rewards.run'

    name = fields.Char('Rewards Batch')
    date_from = fields.Date(readonly=True)
    date_to = fields.Date(readonly=True)
    reward_ids = fields.One2many('mirae.pay.craft', 'pay_reward_id', string='Mirae Rewards')
