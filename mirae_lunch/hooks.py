# -*- coding: utf-8 -*-
from odoo import api, SUPERUSER_ID


def uninstall_hook(cr, registry):
    """Uninstall base `lunch` module and delete all custom parameters."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['ir.config_parameter'].search([('key', '=like', 'mirae_lunch.%')]).unlink()
    lunch = env['ir.module.module'].search([('name', '=', 'lunch')])
    lunch.button_uninstall()
