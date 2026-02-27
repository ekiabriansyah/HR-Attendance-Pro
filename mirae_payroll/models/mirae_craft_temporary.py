
from odoo import models, fields, api, _

class MiraeCraftTemporary(models.Model):
    _name = 'mirae.craft.temporary'

    employee_id = fields.Many2one('hr.employee', string="Employee")
    nominal = fields.Float()
    name = fields.Selection([('1', 'January'), ('2', 'Febuary'),
                             ('3', 'Maret'), ('4', 'April'), ('5', 'Mei'),
                             ('6', 'Juni'), ('7', 'Juli'), ('8', 'Agustus'),
                             ('9', 'September'), ('10', 'Oktober'),
                             ('11', 'November'), ('12', 'Desember')], string="Periode", required=True)
    date_from = fields.Date("From Date")
    date_to = fields.Date("To Date")