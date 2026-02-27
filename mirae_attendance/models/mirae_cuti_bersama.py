from odoo import models, api, fields, _
from odoo.exceptions import UserError, ValidationError

class MiraeCutiBesama(models.Model):
    _name = 'mirae.cuti.public'
    _description = 'Untuk Cuti Bersama Kantor'

    name = fields.Char("Name")
    date_from = fields.Date("Start Date", required=True)
    date_end = fields.Date("End Date", required=True)
    year_cuti = fields.Integer("Year", compute='_year', store=True)
    is_ramadhan = fields.Boolean("Is Ramadhan")
    start_hours = fields.Float("Start Hours")

    @api.constrains('date_end')
    def _check_date(self):
        if self.date_from > self.date_end:
            raise ValidationError(_("Invalid Date !! End date should be greater than the start date"))

    @api.depends('date_from')
    def _year(self):
        for rec in self.filtered(lambda x: x.date_from):
            rec.year_cuti = rec.date_from.year