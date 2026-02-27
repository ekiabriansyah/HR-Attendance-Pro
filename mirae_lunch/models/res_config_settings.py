# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Basic Settings
    lunch_attd_ip = fields.Char('IP Address', config_parameter='mirae_lunch.lunch_attd_ip')
    lunch_attd_port = fields.Char('Port', config_parameter='mirae_lunch.lunch_attd_port')
    lunch_attd_pass = fields.Char('Password', config_parameter='mirae_lunch.lunch_attd_pass')
    lunch_no_live = fields.Boolean('No Live Cap', config_parameter='mirae_lunch.lunch_no_live')

    # Service Settings
    svc_start = fields.Float('Start', config_parameter='mirae_lunch.lunch_svc_start')
    svc_end = fields.Float('End', config_parameter='mirae_lunch.lunch_svc_end')

    @api.constrains('svc_start', 'svc_end')
    def _check_service_hour(self):
        for res in self:
            if res.svc_start < 0 or res.svc_end < 0:
                raise ValidationError(_("Hours must not be negative."))
            if res.svc_start == res.svc_end:
                raise ValidationError(_("Service should not start and end at the same hour."))

    # Custom Messages
    msg_dev_err = fields.Char(config_parameter='mirae_lunch.msg_dev_err')
    msg_svc_stop = fields.Char(config_parameter='mirae_lunch.msg_svc_stop')
    msg_emp_not_found = fields.Char(config_parameter='mirae_lunch.msg_emp_not_found')
    msg_no_ticket = fields.Char(config_parameter='mirae_lunch.msg_no_ticket')
    msg_tix_used = fields.Char(config_parameter='mirae_lunch.msg_tix_used')

    # Video Settings
    custom_vid = fields.Boolean(config_parameter='mirae_lunch.custom_vid')
    video_type = fields.Selection([('attachment', 'Attachment'), ('youtube', 'YouTube')],
                                  config_parameter='mirae_lunch.video_type')

    def _get_video_domain(self):
        return [('mimetype', '=like', 'video/%'), ('public', '=', True)]

    video_file = fields.Many2one('ir.attachment', domain=_get_video_domain,
                                 config_parameter='mirae_lunch.video_file')

    yt_id = fields.Char('YouTube ID', config_parameter='mirae_lunch.video_yt_id')
    yt_pl = fields.Boolean('Playlist', config_parameter='mirae_lunch.video_yt_pl')
