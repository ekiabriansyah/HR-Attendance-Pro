# -*- encoding: utf-8 -*-
import logging
from datetime import date, datetime, timedelta as td

import pymssql
import pytz
from zk import ZK

from odoo import _, fields, models
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as df
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT as dtf

_logger = logging.getLogger(__name__)


class DeviceList(models.Model):
    _name = 'device.list'
    _description = 'List of Device'
    _order = 'id desc'

    name = fields.Char(string="Name", required=True)
    ip = fields.Char(string="IP Address", required=True)
    is_device = fields.Boolean(string="Device", default=True)
    active = fields.Boolean(string="Active", default=True)

    _sql_constraints = [('ip_unique', 'unique(ip)', 'IP Address must be unique!')]

    def _to_domain(self, vals, condition='='):
        domain = []
        for key, value in vals.items():
            domain.append([key, condition, value])
        return domain

    def get_device_log(self, start_date=False, bypass=False):
        """Download logs from devices and update attendances."""
        _logger.info("Downloading Logs from Attendance Devices")

        if self:
            active = self.env['device.list'].browse(self._context.get('active_ids') or self.ids)
        else:
            active = self.env['device.list'].search([('active', '=', True)])

        time_run = float((datetime.now() + td(hours=7)).time().strftime('%H.%M'))
        user_tz = pytz.timezone(self.env.context.get('tz') or self.env.user.tz)

        if datetime.now().strftime("%A") == 'Monday':
            start = (datetime.now() + td(days=-3, hours=7)).date()
        else:
            start = (datetime.now() + td(days=-1, hours=7)).date()

        if start_date:
            start = (start_date if isinstance(start_date, date)
                     else datetime.strptime(str(start_date), df))

        strdatetime = start.strftime(df + " 00:00:00")
        lc_dt = datetime.strptime(strdatetime, dtf).replace(tzinfo=user_tz)

        if ((time_run < 6.00) or (10.0 < time_run < 16.0) or (time_run > 22.00)) and not bypass:
            _logger.warning("Service run outside its intended time")
            return False

        for res in active:
            _logger.info("Device Name: %s", res.name)
            conn = None

            if res.is_device:
                zk = ZK(res.ip, port=4370, timeout=5, password=0,
                        force_udp=False, ommit_ping=False)
                try:
                    conn = zk.connect()
                    conn.disable_device()
                    attendances = zk.get_attendance()
                    attendances = [i for i in attendances
                                   if i.timestamp.replace(tzinfo=user_tz) >= lc_dt]

                    for i in attendances:
                        data, vals = None, None
                        emp = self.env['hr.employee'].search([('employee_number', '=', i.user_id)])
                        if emp:
                            vals = {
                                'device_id': res.id,
                                'employee_id': emp.id,
                                'timestamp': i.timestamp + td(hours=-7)
                            }
                            print('============= vals', vals)
                            data = self.env['device.log'].search(self._to_domain(vals))
                            print('============= data', data)
                            data = data if data else self.env['device.log'].create(vals)
                            print('============= data2', data)
                    conn.enable_device()
                    conn.disconnect()
                except Exception as e:
                    _logger.error("Process Terminated: %s", e)
            else:
                try:
                    conn = pymssql.connect(res.ip, 'sa', 'Br4pr0M15', 'IFaceDB')
                    cur = conn.cursor()
                    cur.execute(
                        '''
                        Select PIN, MIN(event_time) event_time,
                        CONVERT(VARCHAR(12), event_time, 113) DT
                        From [dbo].[acc_transaction]
                        Where PIN <> '' and event_time >= %s
                        Group By PIN, CONVERT(VARCHAR(12), event_time, 113)
                        UNION
                        Select PIN, MAX(event_time) event_time,
                        CONVERT(VARCHAR(12), event_time, 113) DT
                        From [dbo].[acc_transaction]
                        Where PIN <> '' and event_time >= %s Group By PIN,
                        CONVERT(VARCHAR(12), event_time, 113)
                        Order By event_time, PIN
                        ''', (lc_dt, lc_dt))

                    for row in cur:
                        data, vals = None, None
                        emp = self.env['hr.employee'].search([('employee_number', '=', row[0])])
                        if emp:
                            vals = {
                                'device_id': res.id,
                                'employee_id': emp.id,
                                'timestamp': row[1] + td(hours=-7)
                            }
                            data = self.env['device.log'].search(self._to_domain(vals))
                            data = data if data else self.env['device.log'].create(vals)
                    conn.close()
                except Exception as e:
                    _logger.error("Process Terminated: %s", e)

        self.env['hr.attendance'].sync_attendance(start_date)

        _logger.info("Finished Download from Attendance Devices")
        return True

    def sync_att(self):
        self.env['hr.attendance'].sync_attendance()

    def live_capture(self):
        for res in self.env['device.list'].search([('is_device', '=', True)]):
            _logger.info("Device IP Address: %s", res.ip)
            conn = None
            zk = ZK(res.ip, port=4370, timeout=5, password=0,
                    force_udp=False, ommit_ping=False)
            try:
                conn = zk.connect()
                for attendance in conn.live_capture():
                    if attendance is not None:
                        _logger.info("Device: %s %s", type(attendance), attendance)

                conn.enable_device()
                conn.disconnect()
            except Exception as e:
                _logger.error("Live Capture Process Terminated: %s", e)


class DeviceLog(models.Model):
    _name = 'device.log'
    _description = 'Device Log'
    _order = 'timestamp desc'

    device_id = fields.Many2one("device.list", string="Device", index=True)
    employee_id = fields.Many2one(
        'hr.employee', string="Employee", required=True, ondelete='cascade', index=True)
    employee_number = fields.Char(related="employee_id.employee_number")
    timestamp = fields.Datetime(string="Date-Time Log")

    _sql_constraints = [('log_unique',
                         'unique(device_id, employee_id, timestamp)',
                         'Log for employee must be unique!')]

    def device_view_by_domain(self):
        employee = self.env['hr.employee'].search(
            [('user_id', '=', self.env.user.id)], limit=1).ids
        if self.env.user.has_group('mirae_attendance.group_user_user'):
            employee = self.env['hr.employee'].search([]).ids
        return {
            'name': 'Device Log',
            'type': 'ir.actions.act_window',
            'view_type': 'tree',
            'view_mode': 'tree',
            'domain': [('employee_id', 'in', employee)],
            'res_model': 'device.log',
            'target': 'current'
        }
