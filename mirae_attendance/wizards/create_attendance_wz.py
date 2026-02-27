# -*- coding: utf-8 -*-
from datetime import datetime

from odoo import api, fields, models
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT as dtf


class CreateAttendanceWizard(models.TransientModel):
    _name = 'create.attendance.wizard'

    employee_id = fields.Many2one('hr.employee', string='Employee')
    check_in = fields.Datetime("Check In")
    check_out = fields.Datetime("Check Out")
    isdate = fields.Date(string="Date")
    isforget = fields.Selection([('in', 'Forget In'), ('out', 'Forget Out'), ('manual', 'Manual Entry')],
                                string="Type", required=True, default='manual')

    def create_attendance(self):
        attendance = self.env['hr.attendance']
        attendance_manual = attendance.search([('isdate', '=', self.isdate), ('employee_id', '=', self.employee_id.id)])
        # if self.isforget == 'in' or self.isforget == 'out':
        #     for rec in attendance:
        #         if rec.status == 'in' or rec.status == 'out':
        #             if self.isforget == 'out' and rec.employee_id.id == self.employee_id.id and rec.isdate == self.isdate:
        #                 rec.write({
        #                     'check_out': self.check_out,
        #                 })
        #             elif self.isforget == 'in' and rec.employee_id.id == self.employee_id.id and rec.isdate == self.isdate:
        #                 rec.write({
        #                     'check_in': self.check_in,
        #                 })
        if self.isforget == 'manual':
            if not attendance_manual:
                attendance.create({
                    'employee_id': self.employee_id.id,
                    'check_in': self.check_in,
                    'check_out': self.check_out,
                    'isdate': self.isdate,
                    'status': "manual"
                })
        return True


class ForgetRefuseAttendanceWizard(models.TransientModel):
    _name = 'forget.refuse.attendance.wizard'

    employee_id = fields.Many2one('hr.employee', string='Employee')
    time = fields.Datetime("Time")
    isdate = fields.Date(string="Date")
    isforget = fields.Selection([('in', 'Forget In'), ('out', 'Forget Out')], string="Type", readonly=True)

    @api.model
    def default_get(self, fields):
        res = super(ForgetRefuseAttendanceWizard, self).default_get(fields)
        leave = self.env['hr.leave'].browse(self._context['active_ids'])
        attendance = self.env['hr.attendance'].search([
            ('employee_id', '=', leave.employee_id.id), ('isdate', '=', leave.request_date_from)
        ])
        status = "out"
        time = datetime.strptime(leave.request_date_from.strftime("%Y-%m-%d 10:00:00"), dtf)
        for rec in attendance:
            if not rec.check_in and rec.check_out:
                time = datetime.strptime(rec.isdate.strftime("%Y-%m-%d 01:00:00"), dtf)
                status = "in"
        res.update({
            'employee_id': leave.employee_id.id or False,
            'isdate': leave.request_date_from,
            'time': time,
            'isforget' :status
        })
        return res

    def create_attendance(self):
        attendance = self.env['hr.attendance'].search([
            ('employee_id', '=', self.employee_id.id),
            ('isdate', '=', self.isdate),
            ('status', 'in', ['in', 'out'])
        ])
        if self.isforget in ('in', 'out'):
            for rec in attendance:
                if self.isforget == 'out':
                    rec.write({'check_out': self.time})
                if self.isforget == 'in':
                    rec.write({'check_in': self.time})
        return True
