from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'


    def _default_leave_type(self):
         return self.env['hr.leave.type'].search([('name', '=', 'Compensatory Days')], limit=1).id

    allowance_transport = fields.Float()
    allowance_meal = fields.Float()
    punishment = fields.Float()
    work_time = fields.Float()
    type_leave = fields.Many2one('hr.leave.type', domain=[('requires_allocation', '=', 'yes')], default=_default_leave_type)

    def set_values(self):
        res = super().set_values()
        self.env['ir.config_parameter'].set_param('mirae_attendance.allowance_transport', self.allowance_transport or 0)
        self.env['ir.config_parameter'].set_param('mirae_attendance.allowance_meal', self.allowance_meal or 0)
        self.env['ir.config_parameter'].set_param('mirae_attendance.work_time', self.work_time or 0)
        self.env['ir.config_parameter'].set_param('mirae_attendance.punishment', self.punishment or 0)
        self.env['ir.config_parameter'].set_param('mirae_attendance.type_leave', self.type_leave.id)
        return res
    
    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        res['allowance_transport'] = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.allowance_transport')
        res['allowance_meal'] = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.allowance_meal')
        res['punishment'] = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.punishment')
        res['work_time'] = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.work_time')
        params = self.env['ir.config_parameter'].sudo()
        type_leave = params.get_param('mirae_attendance.type_leave')
        res.update(
            type_leave=int(type_leave),
        )
        return res