# -*- coding: utf-8 -*-
from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    card_id = fields.Char('Card ID', help='Card ID in the device.')

    _sql_constraints = [
        ('unique_card', 'unique (card_id)', 'Card ID cannot be duplicated')
    ]

    def toggle_active(self):
        """Remove card ID on employee archival"""
        res = super().toggle_active()
        archived_employees = self.filtered(lambda e: not e.active)
        if archived_employees:
            for employee in archived_employees:
                employee.write({'card_id': None})
        return res
