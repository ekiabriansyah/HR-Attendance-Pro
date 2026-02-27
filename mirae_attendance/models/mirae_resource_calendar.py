from odoo import fields, models, _

class MiraeResourceCalendar(models.Model):
    _inherit = 'resource.calendar'

    work_time = fields.Float(string="Work Time")