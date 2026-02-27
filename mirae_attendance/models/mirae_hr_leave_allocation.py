# -*- coding: utf-8 -*-
from datetime import datetime, time

from odoo import _, fields, models
from odoo.exceptions import UserError


class MiraeHrLeaveAllocation(models.Model):
    _inherit = 'hr.leave.allocation'

    type_create = fields.Selection([('s', 'System Create'), ('m', 'Manual Create')], default="m", required=True)

    def _get_days_off(self, only_holiday=False, only_leaves=False):
        holiday = self.env['resource.calendar.leaves'].search([('resource_id', '=', False)])
        holiday = [d.date_from.date() for d in holiday]
        leaves = self.env['mirae.cuti.public'].search([('is_ramadhan', '=', False)])
        leaves = [d.date_from for d in leaves]
        if only_holiday and not only_leaves:
            return holiday
        if only_leaves and not only_holiday:
            return leaves
        return holiday + leaves

    def action_validate(self):
        day_off = self._get_days_off()
        current_employee = self.env.user.employee_id
        no_employee_requests = [holiday.id for holiday in self.sudo() if holiday.holiday_status_id.employee_requests == 'no']
        if any((holiday.state != 'confirm' and holiday.id not in no_employee_requests and holiday.validation_type != 'no') for holiday in self):
            raise UserError(_('Allocation request must be confirmed in order to approve it.'))

        self.write({
            'state': 'validate',
            'approver_id': current_employee.id
        })

        type_leave = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.type_leave')
        type_id = int(type_leave)
        bulan_ramadhan = self.env['mirae.cuti.public'].search([('is_ramadhan', '=', True)])
        for holiday in self:
            holiday._action_validate_create_childs()
            if bulan_ramadhan.filtered(lambda x, y=holiday: y.date_from >= x.date_from and y.date_from <= x.date_end):
                check_in = datetime.combine(holiday.date_from, time(0,30))
                if holiday.date_from.weekday() == 4:
                    check_out = datetime.combine(holiday.date_from, time(10))
                else:
                    check_out = datetime.combine(holiday.date_from, time(9,30))
            else:
                check_in = datetime.combine(holiday.date_from, time(1))
                if holiday.date_from.weekday() == 4:
                    check_out = datetime.combine(holiday.date_from, time(10,30))
                else:
                    check_out = datetime.combine(holiday.date_from, time(10))
            if holiday.holiday_status_id.id == type_id:
                attendance = self.env['hr.attendance'].search([ ('employee_id', '=', holiday.employee_id.id),('isdate', '=', holiday.date_from)])
                attendance.write({
                    'status': 'tambah'
                })
                if holiday.type_create == 'm' and holiday.number_of_days == 1.125:
                    # if holiday.employee_id.start_date:
                    #     if holiday.date_from > holiday.employee_id.start_date and holiday.date_from.weekday() in [5,6] and not attendance:
                    if (holiday.date_from.weekday() in [5,6] or holiday.date_from in day_off) and not attendance:
                        attendance.create({
                            'employee_id': holiday.employee_id.id,
                            'isdate': holiday.date_from,
                            'check_in': check_in,
                            'check_out': check_out,
                            'status': 'tambah'
                        })
        self.activity_update()
        return True

    def action_refuse(self):
        current_employee = self.env.user.employee_id
        if any(holiday.state not in ['confirm', 'validate', 'validate1'] for holiday in self):
            raise UserError(_('Allocation request must be confirmed or validated in order to refuse it.'))

        self.write({'state': 'refuse', 'approver_id': current_employee.id})
        # If a category that created several holidays, cancel all related
        linked_requests = self.mapped('linked_request_ids')
        if linked_requests:
            linked_requests.action_refuse()
        self.activity_update()

        for holiday in self:
            attendance = self.env['hr.attendance'].search([ ('employee_id', '=', holiday.employee_id.id),('isdate', '>=', holiday.date_from), ('isdate', '<=', holiday.date_to)])
            attendance2 = self.env['hr.attendance'].search([ ('employee_id', '=', holiday.employee_id.id),('isdate', '=', holiday.date_from)])
            if holiday.number_of_days_display == 1:
                attendance.write({
                    'status': False
                })
            else:
                attendance2.unlink()
        return True

    def activity_update(self):
        to_clean, to_do = self.env['hr.leave.allocation'], self.env['hr.leave.allocation']
        for allocation in self:
            if allocation.validation_type != 'no':
                note = _(
                    'New Allocation Request created by %(user)s: %(count)s Days of %(allocation_type)s',
                    user=allocation.create_uid.name,
                    count=allocation.number_of_days,
                    allocation_type=allocation.holiday_status_id.name
                )
                if allocation.state == 'draft':
                    to_clean |= allocation
                elif allocation.state == 'confirm':
                    to_clean |= allocation
                    # allocation.activity_schedule(
                    #     'hr_holidays.mail_act_leave_allocation_approval',
                    #     note=note,
                    #     user_id=allocation.sudo()._get_responsible_for_approval().id or self.env.user.id)
                elif allocation.state == 'validate1':
                    to_clean |= allocation
                    # allocation.activity_feedback(['hr_holidays.mail_act_leave_allocation_approval'])
                    # allocation.activity_schedule(
                    #     'hr_holidays.mail_act_leave_allocation_second_approval',
                    #     note=note,
                    #     user_id=allocation.sudo()._get_responsible_for_approval().id or self.env.user.id)
                elif allocation.state == 'validate':
                    to_do |= allocation
                elif allocation.state == 'refuse':
                    to_clean |= allocation
        if to_clean:
            to_clean.activity_unlink(['hr_holidays.mail_act_leave_allocation_approval', 'hr_holidays.mail_act_leave_allocation_second_approval'])
        if to_do:
            to_do.activity_feedback(['hr_holidays.mail_act_leave_allocation_approval', 'hr_holidays.mail_act_leave_allocation_second_approval'])
