# -*- coding: utf-8 -*-
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    reward_amount = fields.Float("Monetary Reward", config_parameter='mirae_payroll.reward_amount')
