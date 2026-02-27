from odoo import _, api, fields, models
from datetime import datetime, timedelta

class ReportRewards(models.AbstractModel):
    _name = 'report.mirae_payroll.pay_rewards_report'
    
    def _get_report_values(self, docids, data):
        rew_id = data['form']['rewards_id'][0]
        obj_mp = self.env['mirae.pay.craft'].sudo()
        rewards = obj_mp.search([('pay_reward_id', '=', rew_id)], order="employee_id asc")
        employee = rewards.mapped("employee_id")
        return{
            'rewards': rewards,
            'employee': employee
        }