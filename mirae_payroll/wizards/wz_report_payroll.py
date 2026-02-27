# -*- encoding: utf-8 -*-
from datetime import date

from odoo import _, fields, models


class WzReportPayroll(models.TransientModel):
    _name = 'wz.report.payroll'

    def _default_payroll(self):
        domain = []
        payroll = self.env['mirae.payroll.run'].search([])
        for rec in payroll.filtered(lambda x: x.from_date.year == date.today().year):
            domain.append(rec.id)
        return [('id', 'in', domain)]

    payroll_id = fields.Many2one(
        'mirae.payroll.run', string="Name Batch", domain=_default_payroll)
    type_report = fields.Selection([('pdf', 'PDF'), ('xlsx', 'XLSX')])

    def generate_pdf(self):
        if self.type_report == 'pdf':
            active_ids = self.env.context.get('active_ids', [])
            datas = {
                'ids': active_ids,
                'model': self._name,
                'form': self.read()[0]
            }
            return self.env.ref('mirae_payroll.mirae_payroll_report_action').report_action([], data=datas)
        elif self.type_report == 'xlsx':
            active_ids = self.env.context.get('active_ids', [])
            datas = {
                'ids': active_ids,
                'model': self._name,
                'form': self.read()[0]
            }
            return self.env.ref('mirae_payroll.action_mirae_payroll_xlsx_report').report_action([], data=datas)


class WzReportRewards(models.TransientModel):
    _name = 'wz.report.rewards'

    rewards_id = fields.Many2one(
        'mirae.rewards.run', string="Name Batch Rewards")
    type_report = fields.Selection([('pdf', 'PDF'), ('xlsx', 'XLSX')])

    def generate_pdf_rewards(self):
        if self.type_report == 'pdf':
            active_ids = self.env.context.get('active_ids', [])
            datas = {
                'ids': active_ids,
                'model': self._name,
                'form': self.read()[0]
            }
            return self.env.ref('mirae_payroll.mirae_action_rewards').report_action([], data=datas)

        elif self.type_report == 'xlsx':
            active_ids = self.env.context.get('active_ids', [])
            datas = {
                'ids': active_ids,
                'model': self._name,
                'form': self.read()[0]
            }
            return self.env.ref('mirae_payroll.action_mirae_rewards_xlsx_report').report_action([], data=datas)
