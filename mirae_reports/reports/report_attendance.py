import calendar

from datetime import timedelta, datetime
from dateutil.relativedelta import relativedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AttendanceReport(models.AbstractModel):
    _name = 'report.mirae_reports.attendance_employee_report'
    _description = 'Report Attendance'

    def _get_header_info(self, start_date, end_date):
        st_date = fields.Date.from_string(start_date)
        end_date = fields.Date.from_string(end_date)
        return {
            'start_date': fields.Date.to_string(st_date),
            'end_date': fields.Date.to_string(end_date),
        }

    def _date_is_day_off(self, date):
        return date.weekday() in (calendar.SATURDAY, calendar.SUNDAY,)
    
    def _get_attendance(self, date_from, empid, date_to):
        res = []
        type_leave = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.type_leave')
        type_id = int(type_leave)
        count_all, count_izin, count_alpa, count_sakit = 0,0,0,0
        employee = self.env['hr.employee'].browse(empid)
        pub_holiday = self.env['resource.calendar.leaves'].search([('resource_id', '=', False)])
        date_from = fields.Date.from_string(date_from)
        date_to = fields.Date.from_string(date_to)
        number_of_days = (date_to - date_from).days +1
        for x in range(0, number_of_days):
            current = date_from + timedelta(x)
            res.append({'day': current.day, 'color': ''})
            if self._date_is_day_off(current) and not employee.attendance_ids.filtered(lambda x : x.isdate == current and x.check_in and x.check_out) or pub_holiday.filtered(lambda x : x.date_from.date() == current):
                res[x]['color'] = '#ababab'
            elif employee.attendance_ids.filtered(lambda x : x.isdate == current and x.check_in and x.check_out and x.status != 'dinas') and not self._date_is_day_off(current):
                res[x]['color'] = '#3ADF00'
            elif employee.attendance_ids.filtered(lambda x : x.isdate == current and x.check_in and x.check_out) and (pub_holiday.filtered(lambda x : x.date_from.date() == current) or self._date_is_day_off(current)):
                res[x]['color'] = '#81DAF5'
            elif employee.attendance_ids.filtered(lambda x : x.isdate == current and x.check_in and x.check_out and x.status == 'dinas') and not self._date_is_day_off(current):
                res[x]['color'] = '#0000FF'
            elif not employee.attendance_ids.filtered(lambda x : x.isdate == current and x.check_in and x.check_out) and not self._date_is_day_off(current):
                res[x]['color'] = '#FF0000'
        
        # holiday_type = ['confirm','validate'] if holiday_type == 'both' else ['confirm'] if holiday_type == 'Confirmed' else ['validate']
        holidays = self.env['hr.leave'].search([
            ('employee_id', '=', empid), ('state', 'not in', ['draft']),
            ('date_from', '<=', str(date_to)),
            ('date_to', '>=', str(date_from))
        ])
        for holiday in holidays:
            date_from = fields.Datetime.from_string(holiday.date_from)
            date_from = fields.Datetime.context_timestamp(holiday, date_from).date()
            date_to = fields.Datetime.from_string(holiday.date_to)
            date_to = fields.Datetime.context_timestamp(holiday, date_to).date()
            for x in range(0, ((date_to - date_from).days + 1)):
                # if date_from >= date_from and date_from <= date_to:
                #     # res[(date_from-date_from).days]['color'] = holiday.holiday_status_id.color_name
                #     if type_id ==  holiday.holiday_status_id.id and holiday.keterangan_potongan == 'alpa':
                #         count_alpa += holiday.number_of_days
                #     elif type_id ==  holiday.holiday_status_id.id and holiday.keterangan_potongan == 'izin':
                #         count_izin += holiday.number_of_days
                date_from += timedelta(1)
            if type_id ==  holiday.holiday_status_id.id and holiday.keterangan_potongan == 'alpa':
                count_alpa += int(holiday.number_of_days)
            elif type_id ==  holiday.holiday_status_id.id and holiday.keterangan_potongan == 'izin':
                count_izin += int(holiday.number_of_days)
            if type_id != holiday.holiday_status_id.id and holiday.holiday_status_id.is_payment == 'no':
                count_sakit += int(holiday.number_of_days)
                # print("=======",holiday.employee_id.name, count_sakit)
            count_all = int(count_alpa + count_izin + count_sakit)
        return {'emp': employee.name, 'display': res, 'alpa': count_alpa, 'sakit': count_sakit, 'izin': count_izin, 'total': count_all}
    _
    def _get_data_from_report(self, date_from, date_to, employee_ids):
        res = []
        Employee = self.env['hr.employee']
        if employee_ids:
            res.append({'data': [
                    self._get_attendance(date_from, emp.id, date_to)
                    for emp in Employee.browse(employee_ids)
                ]})
        return res
    
    def _get_informasi_status(self):
        res = []
        for holiday in self.env['hr.leave.type'].search([]):
            res.append({'color': holiday.color, 'name': holiday.name})
        return res
    
    def _get_day(self, date_from, date_to):
        res = []
        date_from = fields.Date.from_string(date_from)
        date_to = fields.Date.from_string(date_to)
        number_of_days = (date_to - date_from).days +1
        for x in range(0, number_of_days):
            color = '#ababab' if self._date_is_day_off(date_from) else ''
            res.append({
                'day_str': date_from.strftime('%a'), 
                'day': date_from.day , 
                'color': color,
            })
            date_from = date_from + relativedelta(days=1)
        return res

    def _get_months(self, date_from, date_to):
        res = []
        date_from = fields.Date.from_string(date_from)
        date_to = fields.Date.from_string(date_to)
        while date_from <= date_to:
            last_date = date_from + relativedelta(day=1, months=+1, days=-1)
            if last_date > date_to:
                last_date = date_to
            month_days = (last_date - date_from).days + 1
            res.append({'month_name': date_from.strftime('%B'), 'days': month_days})
            date_from += relativedelta(day=1, months=+1)
        return res

    @api.model
    def _get_report_values(self, docids, data=None):
        if not data.get('form'):
            raise UserError(_("Form content is missing, this report cannot be printed."))
        return {
            'get_header_info': self._get_header_info(data['form']['date_from'], data['form']['date_to']),
            'get_day': self._get_day(data['form']['date_from'], data['form']['date_to']),
            'get_months': self._get_months(data['form']['date_from'], data['form']['date_to']),
            'get_data_from_report': self._get_data_from_report(data['form']['date_from'], data['form']['date_to'],data['form']['employee_ids']),
            'get_informasi_status': self._get_informasi_status(),
        }