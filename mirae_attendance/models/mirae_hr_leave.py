# -*- coding: utf-8 -*-
from datetime import date, datetime, time, timedelta

import pytz
from dateutil.relativedelta import relativedelta
from pytz import timezone

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare


class InheritLeaveType(models.Model):
    _inherit = 'hr.leave.type'

    is_payment = fields.Selection([('payment', 'Attendance'), ('no', 'No Attendance')], default='no', string="Is Attendance")

    def get_employees_days(self, employee_ids, date=None):
        result = {
            employee_id: {
                leave_type.id: {
                    'max_leaves': 0,
                    'leaves_taken': 0,
                    'remaining_leaves': 0,
                    'virtual_remaining_leaves': 0,
                    'virtual_leaves_taken': 0,
                    'closest_allocation_to_expire': False,
                } for leave_type in self
            } for employee_id in employee_ids
        }
        if not date:
            date = fields.Date.to_date(self.env.context.get('default_date_from')) or fields.Date.context_today(self)
        allocations_days_consumed = self._get_employees_days_per_allocation(employee_ids, date)
        leave_keys = ['max_leaves', 'leaves_taken', 'remaining_leaves', 'virtual_remaining_leaves', 'virtual_leaves_taken']
        for employee_id in allocations_days_consumed:
            for holiday_status_id in allocations_days_consumed[employee_id]:
                for allocation in allocations_days_consumed[employee_id][holiday_status_id]:
                    if allocation:
                        if allocation.date_to and (allocation.date_to < date or allocation.date_from > date):
                            continue
                        for leave_key in leave_keys:
                            result[employee_id][holiday_status_id if isinstance(holiday_status_id, int) else holiday_status_id.id][leave_key] += allocations_days_consumed[employee_id][holiday_status_id][allocation][leave_key]
                            # print("======== Con 1", result, type(result))
                    else:
                        result[employee_id][holiday_status_id if isinstance(holiday_status_id, int) else holiday_status_id.id]['closest_allocation_to_expire'] = allocations_days_consumed[employee_id][holiday_status_id][False]['closest_allocation_to_expire']
                        # print("======== Con 2", result, type(result))
                        for leave_key in leave_keys:
                            berlaku = allocations_days_consumed[employee_id][holiday_status_id][False].get(leave_key)
                            if not berlaku:
                                berlaku = 0
                                if allocations_days_consumed[employee_id][holiday_status_id][False].get(leave_key):
                                    result[employee_id][holiday_status_id if isinstance(holiday_status_id, int) else holiday_status_id.id][leave_key] = 0
                                    # print("======== Con 3 Awal", result, type(result))
        # print("======== All", result, type(result))
        return result


class InheritHrHoliday(models.Model):
    _inherit = 'hr.leave'

    def _get_selection(self):
        leave_type = self.env['mirae.cuti.public'].search([('year_cuti', '=', date.today().year), ('is_ramadhan', '=', False)])
        selection = [('izin', 'Izin'), ('alpa', 'Alpa'), ('forget', 'Forget Absen')]
        if leave_type:
            for rec in leave_type:
                selection += [('%s'%rec.id, '%s'%rec.name)]
        else:
            selection = [('izin', 'Izin'), ('alpa', 'Alpa'), ('forget', 'Forget Absen')]
        return selection

    type_create = fields.Selection([('s', 'System Create'), ('m', 'Manual Create')], default="m", required=True)
    hide = fields.Boolean(compute='_get_value_seeting',  tracking=True, default=True)
    keterangan_potongan = fields.Selection(_get_selection, string="Keterangan Potongan")

    def cek_forget_absen(self):
        start = date.today() + relativedelta(days=-7)
        # start = date(2024, 1, 2)
        attendance = self.env['hr.attendance'].search([('isdate', '<', date.today()), ('isdate', '>=', start), ('status', '=', False)])
        for rec in attendance:
            leave = self.env['hr.leave'].search([('keterangan_potongan', '=', 'forget'), ('request_date_from', '=', rec.isdate), ('employee_id', '=', rec.employee_id.id), ('state', '=', 'confirm')])
            hadir_lolos = self.env['hr.leave'].search([('keterangan_potongan', '=', 'alpa'), ('request_date_from', '=', rec.isdate), ('employee_id', '=', rec.employee_id.id), ('state', '=', 'confirm')])
            if leave:
                leave.unlink()
            elif hadir_lolos:
                hadir_lolos.unlink()
        return True

    @api.onchange('holiday_status_id')
    def _onchange_keterangan_potongan(self):
        self.keterangan_potongan = False

    @api.depends('holiday_status_id')
    def _get_value_seeting(self):
        type_leave = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.type_leave')
        type_id = int(type_leave)
        for rec in self:
            if rec.holiday_status_id.id == type_id:
                rec.hide = False
            else:
                rec.hide = True

    @api.constrains('state', 'number_of_days', 'holiday_status_id')
    def _check_holidays(self):
        for holiday in self:
            mapped_days = self.holiday_status_id.get_employees_days((holiday.employee_id | holiday.sudo().employee_ids).ids, holiday.date_from.date())
            if holiday.holiday_type != 'employee'\
                    or not holiday.employee_id and not holiday.sudo().employee_ids\
                    or holiday.holiday_status_id.requires_allocation == 'no':
                continue
            if holiday.employee_id:
                leave_days = mapped_days[holiday.employee_id.id][holiday.holiday_status_id.id]
                if float_compare(leave_days['remaining_leaves'], 0, precision_digits=2) == -1\
                        or float_compare(leave_days['virtual_remaining_leaves'], 0, precision_digits=2) == -1:
                    if holiday.type_create == 'm':
                        raise ValidationError(_('The number of remaining time off is not sufficient for this time off type.\n'
                                                'Please also check the time off waiting for validation.'))
                    if holiday.type_create == 's':
                        continue
            else:
                unallocated_employees = []
                for employee in holiday.sudo().employee_ids:
                    leave_days = mapped_days[employee.id][holiday.holiday_status_id.id]
                    if float_compare(leave_days['remaining_leaves'], self.number_of_days, precision_digits=2) == -1\
                            or float_compare(leave_days['virtual_remaining_leaves'], self.number_of_days, precision_digits=2) == -1:
                        unallocated_employees.append(employee.name)
                if unallocated_employees:
                    raise ValidationError(_('The number of remaining time off is not sufficient for this time off type.\n'
                                            'Please also check the time off waiting for validation.')
                                        + _('\nThe employees that lack allocation days are:\n%s',
                                            (', '.join(unallocated_employees))))

    @api.depends('number_of_days')
    def _compute_number_of_hours_display(self):
        super()._compute_number_of_hours_display()
        for holiday in self:
            period = (holiday.date_to - holiday.date_from).days
            if holiday.date_from and holiday.date_to:
                if not holiday.request_unit_half and not holiday.request_unit_hours:
                    holiday.number_of_hours_display = holiday.number_of_hours_display + 1 + period
                else:
                    holiday.number_of_hours_display = holiday.number_of_hours_display

            else:
                holiday.number_of_hours_display = 0

    def action_approve(self):
        # if validation_type == 'both': this method is the first approval approval
        # if validation_type != 'both': this method calls action_validate() below
        if any(holiday.state != 'confirm' for holiday in self):
            raise UserError(_('Time off request must be confirmed ("To Approve") in order to approve it.'))

        current_employee = self.env.user.employee_id
        self.filtered(lambda hol: hol.validation_type == 'both').write({'state': 'validate1', 'first_approver_id': current_employee.id})


        # Post a second message, more verbose than the tracking message
        action = True
        for holiday in self:
            if holiday.employee_id.user_id:
                user_tz = timezone(holiday.tz)
                utc_tz = pytz.utc.localize(holiday.date_from).astimezone(user_tz)
                holiday.message_post(
                    body=_(
                        'Your %(leave_type)s planned on %(date)s has been accepted',
                        leave_type=holiday.holiday_status_id.display_name,
                        date=utc_tz.replace(tzinfo=None)
                    ),
                    partner_ids=holiday.employee_id.user_id.partner_id.ids)

            type_leave = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.type_leave')
            type_id = int(type_leave)
            attendance = self.env['hr.attendance'].search([ ('employee_id', '=', holiday.employee_id.id),('isdate', '>=', holiday.request_date_from), ('isdate', '<=', holiday.request_date_to)])
            attendance_type2 = self.env['hr.attendance'].search([ ('employee_id', '=', holiday.employee_id.id),('isdate', '=', holiday.request_date_from)])

            if holiday.holiday_status_id.id == type_id:
                if not holiday.keterangan_potongan:
                    attendance_type2.write({
                        'status': 'potong'
                    })
            #     else:
            #         if attendance_type2:
            #             attendance_type2.write({
            #                 'status': str(holiday.holiday_status_id.id)
            #             })

            # if holiday.holiday_status_id.request_unit == 'day' and holiday.holiday_status_id.id != type_id:
            if holiday.holiday_status_id.is_payment == 'payment':
                # if attendance:
                #     for rec in attendance:
                #         hari = 0
                #         start = holiday.request_date_from
                #         while start <= holiday.request_date_to:
                #             start = holiday.request_date_from + timedelta(days=hari)
                #             check_in = datetime.combine(start, time(1))
                #             check_out = datetime.combine(start, time(10))
                #             if rec.isdate == check_in.date():
                #                 rec.write({
                #                     'check_in': False,
                #                     'check_out': False,
                #                     'status': str(holiday.holiday_status_id.id)
                #                 })
                #             hari += 1
                #         else:
                #             hari = 0
                count_day = int((holiday.request_date_to - holiday.request_date_from).days)
                start = holiday.request_date_from
                ramadhan = self.env['mirae.cuti.public'].search([
                    ('date_from', '<=', self.date_to),
                    ('date_end', '>=', self.date_from), ('is_ramadhan', '=', True)], limit=1)
                if not attendance:
                    if count_day >= 1:
                        hari = 0
                        while start < holiday.request_date_to:
                            start = holiday.request_date_from + timedelta(days=hari)
                            if ramadhan and (ramadhan.date_from <= start <= ramadhan.date_end):
                                check_in = datetime.combine(start, time(0,30))
                                check_out = datetime.combine(start, time(9,30))
                            else:
                                check_in = datetime.combine(start, time(1))
                                if start.weekday() == 4:
                                    check_out = datetime.combine(start, time(10,30))
                                else:
                                    check_out = datetime.combine(start, time(10))
                            attendance.create({
                                'employee_id': holiday.employee_id.id,
                                'isdate': start,
                                'check_in': check_in,
                                'check_out': check_out,
                                'status': 'dinas'
                            })
                            hari += 1
                    elif count_day < 1:
                        if ramadhan and (ramadhan.date_from <= start <= ramadhan.date_end):
                            check_in = datetime.combine(start, time(0,30))
                            check_out = datetime.combine(start, time(9,30))
                        else:
                            check_in = datetime.combine(start, time(1))
                            if start.weekday() == 4:
                                check_out = datetime.combine(start, time(10,30))
                            else:
                                check_out = datetime.combine(start, time(10))
                        attendance.create({
                            'employee_id': holiday.employee_id.id,
                            'isdate': start,
                            'check_in': check_in,
                            'check_out': check_out,
                            'status': 'dinas'
                        })
                if attendance:
                    if ramadhan and (ramadhan.date_from <= start <= ramadhan.date_end):
                        check_in = datetime.combine(start, time(0,30))
                        if start.weekday() == 4:
                            check_out = datetime.combine(start, time(10))
                        else:
                            check_out = datetime.combine(start, time(9,30))
                    else:
                        check_in = datetime.combine(start, time(1))
                        if start.weekday() == 4:
                            check_out = datetime.combine(start, time(10,30))
                        else:
                            check_out = datetime.combine(start, time(10))

                    if attendance.check_in:
                        attendance.write({
                            'check_in': check_in,
                            'check_out': check_out,
                            'status': 'dinas'
                        })
            if holiday.keterangan_potongan == 'forget':
                action = self.env.ref('mirae_attendance.action_wz_refuse_add_forget_absen').read()[0]
            else:
                action = True
        self.filtered(lambda hol: not hol.validation_type == 'both').action_validate()
        if not self.env.context.get('leave_fast_create'):
            self.activity_update()
        return action

    def action_refuse(self):
        current_employee = self.env.user.employee_id
        if any(holiday.state not in ['draft', 'confirm', 'validate', 'validate1'] for holiday in self):
            raise UserError(_('Time off request must be confirmed or validated in order to refuse it.'))

        validated_holidays = self.filtered(lambda hol: hol.state == 'validate1')
        validated_holidays.write({'state': 'refuse', 'first_approver_id': current_employee.id})
        (self - validated_holidays).write({'state': 'refuse', 'second_approver_id': current_employee.id})
        # Delete the meeting
        self.mapped('meeting_id').write({'active': False})
        # If a category that created several holidays, cancel all related
        linked_requests = self.mapped('linked_request_ids')
        if linked_requests:
            linked_requests.action_refuse()

        # Post a second message, more verbose than the tracking message
        for holiday in self:
            if holiday.employee_id.user_id:
                holiday.message_post(
                    body=_('Your %(leave_type)s planned on %(date)s has been refused', leave_type=holiday.holiday_status_id.display_name, date=holiday.date_from),
                    partner_ids=holiday.employee_id.user_id.partner_id.ids)
            # count_day = int((holiday.request_date_from - holiday.request_date_to).days)
            if (holiday.type_create == 'm') or (holiday.holiday_status_id.is_payment == 'payment'):
                attendance = self.env['hr.attendance'].search([('employee_id', '=', holiday.employee_id.id), (
                    'isdate', '>=', holiday.request_date_from), ('isdate', '<=', holiday.request_date_to)])
                attendance.unlink()
            if (holiday.type_create == 's') and (holiday.keterangan_potongan != 'forget'):
                attendance = self.env['hr.attendance'].search(
                    [('employee_id', '=', holiday.employee_id.id), ('isdate', '=', holiday.request_date_from)])
                attendance.write({'status': False})

            holiday.activity_update()
            if holiday.keterangan_potongan == 'forget':
                action = self.env.ref('mirae_attendance.action_wz_refuse_add_forget_absen').read()[0]
            else:
                action = True
        return action

    def activity_update(self):
        to_clean, to_do = self.env['hr.leave'], self.env['hr.leave']
        for holiday in self:
            note = _(
                'New %(leave_type)s Request created by %(user)s',
                leave_type=holiday.holiday_status_id.name,
                user=holiday.create_uid.name,
            )
            if holiday.state == 'draft':
                to_clean |= holiday
            elif holiday.state == 'confirm':
                to_clean |= holiday
                # holiday.activity_schedule(
                #     'hr_holidays.mail_act_leave_approval',
                #     note=note,
                #     user_id=holiday.sudo()._get_responsible_for_approval().id or self.env.user.id)
            elif holiday.state == 'validate1':
                to_clean |= holiday
                # holiday.activity_feedback(['hr_holidays.mail_act_leave_approval'])
                # holiday.activity_schedule(
                #     'hr_holidays.mail_act_leave_second_approval',
                #     note=note,
                #     user_id=holiday.sudo()._get_responsible_for_approval().id or self.env.user.id)
            elif holiday.state == 'validate':
                to_do |= holiday
            elif holiday.state == 'refuse':
                to_clean |= holiday
        if to_clean:
            to_clean.activity_unlink(['hr_holidays.mail_act_leave_approval', 'hr_holidays.mail_act_leave_second_approval'])
        if to_do:
            to_do.activity_feedback(['hr_holidays.mail_act_leave_approval', 'hr_holidays.mail_act_leave_second_approval'])
