# -*- coding: utf-8 -*-
import copy
import math
from datetime import date, datetime, time, timedelta

import babel

from odoo import _, api, fields, models, tools
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as df
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT as dtf
from odoo.tools.misc import format_duration


class MiraeAttendance(models.Model):
    _inherit = 'hr.attendance'
    _order = 'isdate desc, employee_id'

    def _get_selection(self):
        selection = [('holiday', 'Holiday'), ('in', 'Forget IN'), ('out', 'Forget OUT'),
                     ('manual', 'Manual Entry'), ('dinas', 'Dinas Luar Kota'),
                     ('potong', 'Potong Cuti'), ('tambah', 'Tambah Cuti')]
        return selection

    employee_number = fields.Char(related="employee_id.employee_number")
    is_staff = fields.Boolean(related="employee_id.staff", store=True)
    check_in = fields.Datetime(required=False)
    isdate = fields.Date(string="Date", required=True)
    isdays = fields.Char(string="Day Name", compute='_compute_days', store=False)
    status = fields.Selection(_get_selection, string="Status", readonly=True)
    balance_hours = fields.Float(
        string='Balance Hours', compute='_compute_balance_hours', store=True, readonly=True)
    isreward = fields.Boolean(string='Reward', compute='_get_status_reward')
    ispay = fields.Boolean(string="Is Pay", readonly=True, default=False)

    _sql_constraints = [('att_unique', 'unique(employee_id, isdate)', 'Attendance must be unique!')]

    def check_forget(self):
        """Update attendance status for forgetting to check in/out."""
        date_today = (datetime.now() + timedelta(hours=7)).date()
        attendance = self.env['hr.attendance'].search([
            ('isdate', '<', date_today), ('status', '=', None), '|',
            ('check_in', '=', None), ('check_out', '=', None)
        ])
        for rec in attendance:
            if not rec.check_in:
                rec.write({'status': 'in'})
            elif not rec.check_out:
                rec.write({'status': 'out'})

    @api.constrains('check_in', 'check_out', 'employee_id')
    def _check_validity(self):
        pass

    @api.depends('check_in')
    def _get_date(self):
        dt = (datetime.now() + timedelta(hours=7)).date()
        for rec in self:
            if rec.check_in:
                rec.isdate = rec.check_in.date()
            elif rec.check_out:
                rec.isdate = rec.check_out.date()
            else:
                rec.isdate = dt

    def _get_status_reward(self):
        for rec in self:
            if rec.balance_hours < 0.0:
                rec.write({'isreward': True})
            else:
                rec.write({'isreward': False})

    def _get_ramadhan_period(self, date_from, date_to):
        ramadhan = self.env['mirae.cuti.public'].search(
            [('date_from', '<=', date_from), ('date_end', '>=', date_to),
             ('is_ramadhan', '=', True)], limit=1)
        return ramadhan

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

    def _get_balance_hours(self, balance_hours):
        bal = math.floor(balance_hours) * -1
        num = 0.125 * bal

        match bal:
            case 1:
                req = '16'
            case 2:
                req = '15'
            case 3:
                req = '14'
            case 4:
                req = '13'
            case 5:
                req = '12'
            case 6:
                req = '11'
            case 7:
                req = '10'
            case 8:
                req = '9'
            case _:
                req, num = '', 0.0

        return req, bal, num

    @api.depends('isdate')
    def _compute_days(self):
        for attendance in self:
            attendance.isdays = attendance.isdate.strftime("%A")

    @api.depends('check_in', 'check_out')
    def _compute_worked_hours(self):
        day_off = self._get_days_off()
        for rec in self:
            if rec.check_out and rec.check_in:
                is_in = self.env['resource.calendar.attendance'].search(
                    [('calendar_id', '=', rec.employee_id.resource_calendar_id.id),
                     ('dayofweek', '=', rec.isdate.weekday()),
                     ('day_period', '=', 'morning')], limit=1)

                time_in = datetime.strptime(
                    rec.isdate.strftime("%Y-%m-%d ") +
                    str(is_in.hour_from).replace('.', ':'), "%Y-%m-%d %H:%M"
                ) + timedelta(hours=-7)

                ramadhan = self._get_ramadhan_period(rec.check_in, rec.check_out)

                if ramadhan and rec.isdate.weekday() <= 4 and not rec.isdate in day_off:
                    time_in = datetime.strptime(rec.isdate.strftime(
                        "%Y-%m-%d " + format_duration(ramadhan.start_hours)),
                        "%Y-%m-%d %H:%M"
                    ) + timedelta(hours=-7)

                if rec.check_in > time_in:
                    delta = rec.check_out - rec.check_in
                else:
                    delta = rec.check_out - time_in

                rec.worked_hours = delta.total_seconds() / 3600.0
            else:
                rec.worked_hours = False

    @api.depends('worked_hours')
    def _compute_balance_hours(self):
        day_off = self._get_days_off()
        work_time = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.work_time')
        work_time = float(work_time)

        for rec in self:
            ramadhan = self._get_ramadhan_period(rec.check_in, rec.check_out)
            if (rec.worked_hours > 0.0 and rec.isdate.weekday() <= 4 and not rec.isdate in day_off):
                wtime = 9.50 if rec.isdate.weekday() == 4 and not ramadhan else work_time
                rec.balance_hours = rec.worked_hours - wtime
            elif rec.isdate.weekday() in [5, 6] or rec.isdate in day_off:
                total = timedelta(hours=rec.worked_hours)
                rec.balance_hours = total.total_seconds() / 3600.0

    def sync_attendance(self, start_date=False):
        """Create or update attendance data with latest logs."""
        if datetime.now().strftime("%A") == 'Monday':
            dt_first = (datetime.now() + timedelta(days=-3, hours=7)).date()
        else:
            dt_first = (datetime.now() + timedelta(days=-1, hours=7)).date()

        if start_date:
            dt_first = (start_date if isinstance(start_date, date)
                        else datetime.strptime(str(start_date), df))

        date_today = (datetime.now() + timedelta(hours=7)).date()
        day_off = self._get_days_off()

        state = ['dinas']

        while dt_first <= date_today:
            isdt_from = datetime.strptime(dt_first.strftime(
                df + " 00:00:00"), dtf) + timedelta(hours=-7)
            isdt_to = datetime.strptime(dt_first.strftime(
                df + " 23:59:59"), dtf) + timedelta(hours=-7)

            rows = self.env['hr.employee'].with_context(active=True).search([])
            log = self.env['device.log'].search([
                ('timestamp', '>=', isdt_from),
                ('timestamp', '<=', isdt_to)
            ])

            for row in rows.filtered(lambda x: x.id in log.employee_id.ids):
                attd = self.env['hr.attendance'].search(
                    [('employee_id', '=', row.id), ('isdate', '=', dt_first)])
                rc = self.env['resource.calendar'].search(
                    [('id', '=', row.resource_calendar_id.id)], limit=1)

                # Skip any attendances with updated status
                if attd and attd.status in state:
                    continue

                if dt_first.weekday() in [5, 6] or dt_first in day_off:
                    # For days-off (weekend, holiday, leaves)
                    att_in = self.env['device.log'].search([
                        ('employee_id', '=', row.id), ('timestamp', '>=', isdt_from),
                        ('timestamp', '<=', isdt_to)], limit=1, order='timestamp asc')
                    att_out = self.env['device.log'].search([
                        ('employee_id', '=', row.id), ('timestamp', '>=', isdt_from),
                        ('timestamp', '<=', isdt_to)], limit=1, order='timestamp desc')

                    if att_in.timestamp + timedelta(hours=1) < att_out.timestamp:
                        if not attd:
                            self.env['hr.attendance'].create({
                                'employee_id': row.id,
                                'isdate': dt_first,
                                'check_in': att_in.timestamp,
                                'check_out': att_out.timestamp
                            })
                        else:
                            attd.write({
                                'check_in': att_in.timestamp,
                                'check_out': att_out.timestamp
                            })
                else:
                    # For regular days
                    time_in = self.env['resource.calendar.attendance'].search([
                        ('calendar_id', '=', rc.id),
                        ('dayofweek', '=', dt_first.weekday()),
                        ('day_period', '=', 'morning')], limit=1)
                    time_out = self.env['resource.calendar.attendance'].search([
                        ('calendar_id', '=', rc.id),
                        ('dayofweek', '=', dt_first.weekday()),
                        ('day_period', '=', 'afternoon')], limit=1)

                    to_in = datetime.strptime(dt_first.strftime("%Y-%m-%d ") + str(
                        time_in.hour_to).replace('.', ':'),
                        "%Y-%m-%d %H:%M") + timedelta(hours=-7)
                    frm_out = datetime.strptime(dt_first.strftime("%Y-%m-%d ") + str(
                        time_out.hour_from).replace('.', ':'),
                        "%Y-%m-%d %H:%M") + timedelta(hours=-7)

                    att_in = self.env['device.log'].search([
                        ('employee_id', '=', row.id), ('timestamp', '>=', isdt_from),
                        ('timestamp', '<=', to_in)], limit=1, order='timestamp asc')
                    att_out = self.env['device.log'].search([
                        ('employee_id', '=', row.id), ('timestamp', '>=', frm_out),
                        ('timestamp', '<=', isdt_to)], limit=1, order='timestamp desc')

                    vals = {
                        'employee_id': row.id,
                        'isdate': dt_first,
                        'check_in': att_in.timestamp,
                        'check_out': att_out.timestamp,
                        'status': None
                    }

                    # Check In OK + Check Out OK
                    if att_in.timestamp and att_out.timestamp:
                        if not attd:
                            self.env['hr.attendance'].create(vals)
                        else:
                            attd.write({
                                'check_in': attd.check_in if (attd.check_in and attd.check_in <= att_in.timestamp) else att_in.timestamp,
                                'check_out': attd.check_out if (attd.check_out and attd.check_out >= att_out.timestamp) else att_out.timestamp,
                                'status': None
                            })
                    # Check In OK + Check Out NG
                    elif att_in.timestamp and not att_out.timestamp:
                        if not attd:
                            vals['check_out'] = None
                            vals['status'] = 'out' if dt_first != date_today else None
                            self.env['hr.attendance'].create(vals)
                        else:
                            attd.write({
                                'check_in': attd.check_in if (attd.check_in and attd.check_in <= att_in.timestamp) else att_in.timestamp,
                                'check_out': attd.check_out or None,
                                'status': 'out' if dt_first != date_today else None
                            })
                    # Check In NG + Check Out OK
                    elif not att_in.timestamp and att_out.timestamp:
                        if not attd:
                            vals['check_in'] = None
                            vals['status'] = 'in' if dt_first != date_today else None
                            self.env['hr.attendance'].create(vals)
                        else:
                            attd.write({
                                'check_in': attd.check_in or None,
                                'check_out': attd.check_out if (attd.check_out and attd.check_out >= att_out.timestamp) else att_out.timestamp,
                                'status': 'in' if dt_first != date_today else None
                            })

            dt_first += timedelta(days=1)

    def create_overtime(self, start_date=False, end_date=False):
        """Create leave allocation from overtime data."""
        date_from = (datetime.now() + timedelta(days=-4, hours=7)).date()
        date_to = (datetime.now() + timedelta(days=-1, hours=7)).date()

        if start_date:
            date_from = (start_date if isinstance(start_date, date)
                         else datetime.strptime(str(start_date), df))

        if end_date:
            date_to = (end_date if isinstance(end_date, date)
                       else datetime.strptime(str(end_date), df))

        type_id = int(self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.type_leave'))
        day_off = self._get_days_off()
        locale = self.env.context.get('lang') or 'en_US'

        attendance = self.env['hr.attendance'].search([('isdate', '>=', date_from), ('isdate', '<=', date_to), ('employee_id.staff', '=', True)])
        attendance.sorted(lambda a: a.employee_id.name)

        for rec in attendance:
            # Flag for record creation
            create = False

            check_count = datetime.strptime(rec.isdate.strftime("%Y-%m-%d 01:10:00"), dtf)
            end_day = rec.isdate.replace(month=12, day=31)
            ttime = datetime.combine(fields.Date.from_string(rec.isdate), time.min)

            # Check for existing leave allocation
            alloc = self.env['hr.leave.allocation'].search([
                ('employee_id', '=', rec.employee_id.id),
                ('date_from', '=', rec.isdate)
            ])

            # Values for allocation
            vals = {
                'holiday_type': 'employee',
                'name': _('Overtime of %s for %s') % (rec.employee_id.name, tools.ustr(babel.dates.format_date(date=ttime, format='dd-MMMM-y', locale=locale))),
                'employee_id': rec.employee_id.id,
                'holiday_status_id': type_id,
                'allocation_type': 'regular',
                'date_from': rec.isdate,
                'date_to': end_day,
                'number_of_days': 0.125,  # 1 hour from 8 working hours per day
                'state': 'confirm',
                'type_create': 's',
            }

            # Check for regular days
            if (rec.isdate.weekday() not in [5, 6] and rec.isdate not in day_off) and rec.worked_hours >= 11.00:
                create = True

            # Check for days-off (weekend, holiday, leaves)
            if (rec.isdate.weekday() in [5, 6] or rec.isdate in day_off) and (rec.check_in and rec.check_in <= check_count):
                create = True
                vals['duration_display'] = 9.0 if rec.worked_hours >= 8.0 else round(rec.worked_hours, 2)
                vals['number_of_days'] = 1.125 if rec.worked_hours >= 8.0 else rec.worked_hours / 8

            # Create new allocation if all conditions are fulfilled
            if create and not alloc:
                self.env['hr.leave.allocation'].create(vals)

        return True

    def create_penalty(self, start_date=False, end_date=False):
        """Create leave penalty from attendance data."""
        date_from = (datetime.now() + timedelta(days=-4, hours=7)).date()
        date_to = (datetime.now() + timedelta(days=-1, hours=7)).date()

        if start_date:
            date_from = (start_date if isinstance(start_date, date)
                         else datetime.strptime(str(start_date), df))

        if end_date:
            date_to = (end_date if isinstance(end_date, date)
                       else datetime.strptime(str(end_date), df))

        dayoff_h = self._get_days_off(only_holiday=True)  # Holidays
        dayoff_l = self._get_days_off(only_leaves=True)   # Joint Leaves

        type_id = int(self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.type_leave'))

        attendance = self.env['hr.attendance'].search([('isdate', '>=', date_from), ('isdate', '<=', date_to), ('employee_id.staff', '=', True)])
        attendance = [att for att in attendance if att.isdate.weekday() not in [5, 6] and att.isdate not in dayoff_h]

        employee = self.env['hr.employee'].search([('staff', '=', True), ('id', '!=', self.env.ref('base.user_admin').employee_id.id)])
        employee.sorted(lambda e: e.name)

        for emp in employee:
            att = [d for d in attendance if d.employee_id == emp]

            for dt in [date_from + timedelta(x) for x in range(0, (date_to - date_from).days + 1)]:
                # Skip weekend and holidays
                if dt.weekday() in [5, 6] or dt in dayoff_h:
                    continue

                # Skip newly joined employee
                if emp.start_date and (dt < emp.start_date):
                    continue

                # Shared values for leave requests
                base_vals = {
                    'holiday_type': 'employee',
                    'employee_id': emp.id,
                    'all_employee_ids': emp.id,
                    'holiday_status_id': type_id,
                    'request_date_from': dt,
                    'request_date_to': dt,
                    'date_from': dt,
                    'date_to': dt,
                    'type_create': 's',
                }

                # Find any existing leave requests
                leaves = self.env['hr.leave'].search([
                    ('employee_id', '=', emp.id),
                    ('request_date_from', '=', dt)
                ])

                # Find any existing approved leave requests
                approved = self.env['hr.leave'].search([
                    ('employee_id', '=', emp.id),
                    ('request_date_from', '<=', dt),
                    ('request_date_to', '>=', dt),
                    ('state', '=', 'validate')
                ])

                # Punishment
                if (
                    any(
                        a.isdate == dt
                        and a.check_in and a.check_out and a.balance_hours <= -0.01
                        for a in att
                    )
                    and not
                    any(
                        l.request_date_from == dt
                        and l.name == 'Punishment'
                        for l in leaves
                    )
                ):
                    rec = next(
                        a for a in att if a.isdate == dt
                        and a.check_in and a.check_out and a.balance_hours <= -0.01
                    )
                    req, bal, num = self._get_balance_hours(rec.balance_hours)
                    val = copy.deepcopy(base_vals)
                    val['request_unit_hours'] = True
                    val['request_hour_from'] = req
                    val['request_hour_to'] = '17'
                    val['duration_display'] = bal
                    val['number_of_days'] = num
                    val['name'] = 'Punishment'
                    self.env['hr.leave'].create(val)

                # Forget Attendance
                if (
                    any(
                        a.isdate == dt
                        and ((a.check_in and not a.check_out)
                        or (not a.check_in and a.check_out))
                        and a.status in ['in', 'out']
                        for a in att
                    )
                    and not
                    any(
                        l.request_date_from == dt
                        and l.name == 'Forget Absen'
                        for l in leaves
                    )
                ):
                    val = copy.deepcopy(base_vals)
                    val['duration_display'] = 9
                    val['number_of_days'] = 1
                    val['keterangan_potongan'] = 'forget'
                    val['name'] = 'Forget Absen'
                    self.env['hr.leave'].create(val)

                # Joint Leaves
                if (
                    dt in dayoff_l
                    and not any(a.isdate == dt for a in att)
                    and not
                    any(
                        l.request_date_from == dt and l.name == 'Cuti Bersama'
                        for l in leaves
                    )
                    and not approved
                ):
                    rec = self.env['mirae.cuti.public'].search(
                        [('date_from', '=', dt), ('is_ramadhan', '=', False)], limit=1
                    )
                    val = copy.deepcopy(base_vals)
                    val['duration_display'] = 9
                    val['number_of_days'] = 1
                    val['keterangan_potongan'] = str(rec.id)
                    val['name'] = 'Cuti Bersama'
                    self.env['hr.leave'].create(val)

                # Absence
                if (
                    dt not in dayoff_l
                    and not any(a.isdate == dt for a in att)
                    and not
                    any(
                        l.request_date_from == dt
                        and l.name == 'Not Present'
                        for l in leaves
                    )
                    and not approved
                ):
                    val = copy.deepcopy(base_vals)
                    val['duration_display'] = 9
                    val['number_of_days'] = 1
                    val['keterangan_potongan'] = 'alpa'
                    val['name'] = 'Not Present'
                    self.env['hr.leave'].create(val)

        return True
