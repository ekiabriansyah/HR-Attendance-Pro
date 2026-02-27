# -*- coding: utf-8 -*-
from datetime import date, datetime, timedelta

from dateutil.relativedelta import relativedelta
from odoo.tools.misc import format_duration

from odoo import _, api, fields, models


class WzRewards(models.TransientModel):
    _name = 'wz.rewards'
    _description = 'Check Employee Rewards'

    def _default_year(self):
        year = int(datetime.now().strftime("%Y"))
        return year

    name = fields.Selection([('1', 'January'), ('2', 'February'),
                             ('3', 'March'), ('4', 'April'), ('5', 'May'),
                             ('6', 'June'), ('7', 'July'), ('8', 'August'),
                             ('9', 'September'), ('10', 'October'),
                             ('11', 'November'), ('12', 'December')],
                            string="Period", required=True)
    date_from = fields.Date("From Date")
    date_to = fields.Date("To Date")
    years = fields.Integer("Year", default=_default_year)

    @api.onchange('name', 'years')
    def _onchange_period(self):
        if int(self.name) not in list(range(1, 13)):
            self.name = '1'
        self.date_from = date.today().replace(
            year=self.years, month=int(self.name), day=1)
        self.date_to = self.date_from + \
            relativedelta(months=+1, day=1, days=-1)

    def check_rewards(self):
        """Generate reward data for all employees on a given month."""
        employees = self.env['hr.employee'].search([('staff', '=', True)])
        rewards = self.env['mirae.craft.temporary'].search([])
        att = self.env['hr.attendance'].search(
            [('isdate', '>=', self.date_from), ('isdate', '<=', self.date_to),
             ('status', 'in', ['dinas', 'tambah', False])])
        public_holidays = self.env['resource.calendar.leaves'].search(
            [('date_from', '>=', self.date_from), ('date_to', '<=', self.date_to),
             ('resource_id', '=', False)])
        joint_leaves = self.env['mirae.cuti.public'].search(
            [('year_cuti', '=', date.today().year), ('is_ramadhan', '=', False)])

        # Need to take precautions for Ramadhan, since it can either:
        # 1. Exist only within a single month
        # 2. Overlap between two months (but no more)
        # 3. Happen twice within a single year (approx. once every 30 years)
        # Due to this, we only count the Ramadhan if it actually overlaps
        # with the dates of the current month, and only take one Ramadhan period
        ramadhan = self.env['mirae.cuti.public'].search(
            [('date_from', '<=', self.date_to), ('date_end', '>=', self.date_from),
             ('is_ramadhan', '=', True)], limit=1)

        # List and count all holidays and joint leaves
        lst_hld = []

        count_holiday = len(public_holidays.filtered(
            lambda det: det.date_from.date() >= self.date_from
            and det.date_to.date() <= self.date_to))
        count_leave = len(joint_leaves.filtered(
            lambda det: det.date_from >= self.date_from
            and det.date_end <= self.date_to))

        for day in public_holidays.filtered(
                lambda det: det.date_from.date() >= self.date_from
                and det.date_to.date() <= self.date_to):
            lst_hld.append(day.date_from.date())

        for day in joint_leaves.filtered(
                lambda det: det.date_from >= self.date_from
                and det.date_end <= self.date_to):
            lst_hld.append(day.date_from)

        # Remove duplicates in case of overlapping holiday and joint leaves
        lst_hld = list(set(lst_hld))

        # Starting hour
        str_datetime = self.date_from.strftime("%Y-%m-%d 08:00:59")
        lc_dt = datetime.strptime(str_datetime, "%Y-%m-%d %H:%M:%S")

        td = timedelta(hours=7)
        range_date = (self.date_from + timedelta(idx + 1)
                      for idx in range((self.date_to - self.date_from).days + 1))
        count_weekday = sum(1 for day in range_date if day.weekday() < 5)

        # Obtain reward amount from config
        base_rwrd = self.env['ir.config_parameter'].sudo().get_param('mirae_payroll.reward_amount')
        base_rwrd = float(base_rwrd)

        # Delete all previous reward data
        if rewards:
            rewards.unlink()

        # Loop through employee attendances
        for rec in employees:
            # The names are actually misnomers since they only
            # count perfect attendances (not late etc.)
            attendance, overtime, overtime_leave, = 0, 0, 0

            if ramadhan:
                # Ramadhan has its own specific starting hour (configurable)
                ramadhan_start = datetime.strptime(self.date_from.strftime(
                    "%Y-%m-%d " + format_duration(ramadhan.start_hours) + ":59"),
                    "%Y-%m-%d %H:%M:%S"
                )
                # All data are counted from non-Ramadhan days plus Ramadhan days,
                # each with a different starting hour
                attendance = \
                    len(att.filtered(
                        lambda x, rec=rec, td=td, lc_dt=lc_dt:
                        x.employee_id.id == rec.id and x.check_in and x.check_out
                        and (x.check_in + td).strftime("%H:%M:%S") <= lc_dt.strftime("%H:%M:%S")
                        and (ramadhan.date_from > x.isdate or ramadhan.date_end < x.isdate)
                        and x.isdate >= self.date_from and x.isdate <= self.date_to
                        and x.worked_hours >= 9.0 and x.isdate.weekday() in [0, 1, 2, 3, 4]
                        and x.isdate not in lst_hld)) + \
                    len(att.filtered(
                        lambda x, rec=rec, td=td, lc_dt=ramadhan_start:
                        x.employee_id.id == rec.id and x.check_in and x.check_out
                        and (x.check_in + td).strftime("%H:%M:%S") <= lc_dt.strftime("%H:%M:%S")
                        and (ramadhan.date_from <= x.isdate <= ramadhan.date_end)
                        and x.isdate >= self.date_from and x.isdate <= self.date_to
                        and x.worked_hours >= 9.0 and x.isdate.weekday() in [0, 1, 2, 3, 4]
                        and x.isdate not in lst_hld))
            else:
                # All data are counted uniformly with the same starting hour
                attendance = len(att.filtered(
                    lambda x, rec=rec, td=td, lc_dt=lc_dt:
                    x.employee_id.id == rec.id and x.check_in and x.check_out
                    and (x.check_in + td).strftime("%H:%M:%S") <= lc_dt.strftime("%H:%M:%S")
                    and x.isdate >= self.date_from and x.isdate <= self.date_to
                    and x.worked_hours >= 9.0 and x.isdate.weekday() in [0, 1, 2, 3, 4]
                    and x.isdate not in lst_hld))

            # All overtimes are counted the same regardless of Ramadhan
            overtime = len(att.filtered(
                lambda x, rec=rec, td=td, lc_dt=lc_dt:
                x.employee_id.id == rec.id and x.check_in and x.check_out
                and (x.check_in + td).strftime("%H:%M:%S") <= lc_dt.strftime("%H:%M:%S")
                and x.isdate >= self.date_from and x.isdate <= self.date_to
                and x.worked_hours >= 8.0 and x.isdate.weekday() in [5, 6]
                and x.isdate not in lst_hld))
            overtime_leave = len(att.filtered(
                lambda x, rec=rec, td=td, lc_dt=lc_dt, lst_hld=lst_hld:
                x.employee_id.id == rec.id and x.check_in and x.check_out
                and (x.check_in + td).strftime("%H:%M:%S") <= lc_dt.strftime("%H:%M:%S")
                and x.isdate >= self.date_from and x.isdate <= self.date_to
                and x.worked_hours >= 8.0 and x.isdate in lst_hld))

            presence = attendance + overtime + overtime_leave

            # Takes account of individual overtimes on days off
            # so the value might vary per employee
            net_day = (count_weekday - count_holiday - count_leave) + \
                len(att.filtered(
                    lambda x, y=rec: x.employee_id.id == y.id
                    and x.check_in and x.check_out
                    and x.isdate >= self.date_from and x.isdate <= self.date_to
                    and x.isdate.weekday() in [5, 6])) + \
                len(att.filtered(
                    lambda x, y=rec: x.employee_id.id == y.id
                    and x.check_in and x.check_out
                    and x.isdate >= self.date_from and x.isdate <= self.date_to
                    and x.isdate in lst_hld))

            reward_money = rec.rewards if rec.dif_staff else base_rwrd

            if presence == net_day:
                rewards.create({
                    'employee_id': rec.id,
                    'nominal': reward_money,
                    'name': self.name,
                    'date_from': self.date_from,
                    'date_to': self.date_to
                })

        return {
            'name': _('Rewards'),
            'res_model': 'mirae.craft.temporary',
            'type': 'ir.actions.client',
            'tag': 'reload'
        }
