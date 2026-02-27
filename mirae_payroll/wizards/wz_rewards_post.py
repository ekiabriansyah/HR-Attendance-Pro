# -*- coding: utf-8 -*-
from odoo.exceptions import ValidationError

from odoo import _, api, fields, models


class WzRewardsPost(models.TransientModel):
    _name = 'wz.rewards.post'

    alert = fields.Text(default="Are you sure you want to post the rewards?")
    employee_ids = fields.Many2many(
        'hr.employee', 'ployee', string="Employee Ids")
    start = fields.Date(readonly=True)
    end = fields.Date(readonly=True)
    name = fields.Selection([('1', 'January'), ('2', 'February'),
                             ('3', 'March'), ('4', 'April'), ('5', 'May'),
                             ('6', 'June'), ('7', 'July'), ('8', 'August'),
                             ('9', 'September'), ('10', 'October'),
                             ('11', 'November'), ('12', 'December')],
                            string="Periode", required=True)

    @api.model
    def default_get(self, fields):
        res = super(WzRewardsPost, self).default_get(fields)
        mpt = self.env['mirae.craft.temporary'].search([])
        employee_ids = []
        if mpt:
            name = mpt.mapped("name")
            start = mpt.mapped("date_from")
            end = mpt.mapped("date_to")
            employee_ids += mpt.employee_id.ids
        else:
            raise ValidationError(_("No data"))
        res['employee_ids'] = [(6, 0, employee_ids)]
        res['start'] = start[1]
        res['end'] = end[1]
        res['name'] = name[1]
        return res

    def post_rewards(self):
        rewards_check = self.env['mirae.pay.craft'].search(
            [('date_from', '>=', self.start), ('date_to', '<=', self.end)])
        pay_rewards = self.env['mirae.pay.craft']
        temporary = self.env['mirae.craft.temporary'].search([])
        if not rewards_check:
            for rec in temporary:
                if not rewards_check.filtered(lambda x: x.employee_id.id == rec.employee_id):
                    pay_rewards.create({
                        'employee_id': rec.employee_id.id,
                        'name': self.name,
                        'nominal': rec.nominal,
                        'date_from': self.start,
                        'date_to': self.end
                    })
                else:
                    raise ValidationError(
                        _("Employee '%s' Reward money has been paid") % (rec.employee_id.name))
            self.create_batch()
            temporary.unlink()
        else:
            # temporary.unlink()
            # for emp in rewards_check:
            raise ValidationError(_("Batch Reward money has been paid"))

    def create_batch(self):
        name = self.env['ir.sequence'].next_by_code(
            'sequence.batch.payroll.rewards')
        mp = self.env['mirae.pay.craft'].search(
            [('date_from', '=', self.start), ('date_to', '=', self.end)])
        pay_run = self.env['mirae.rewards.run']
        month = ""
        if self.name == '1':
            month = "January"
        elif self.name == '2':
            month = "February"
        elif self.name == '3':
            month = "March"
        elif self.name == '4':
            month = "April"
        elif self.name == '5':
            month = "May"
        elif self.name == '6':
            month = "June"
        elif self.name == '7':
            month = "July"
        elif self.name == '8':
            month = "August"
        elif self.name == '9':
            month = "September"
        elif self.name == '10':
            month = "October"
        elif self.name == '11':
            month = "November"
        elif self.name == '12':
            month = "December"
        pay_run.create({
            'name': name + month + "-" + str(self.start.year),
            'date_from': self.start,
            'date_to': self.end,
            'reward_ids': mp.ids,
        })
