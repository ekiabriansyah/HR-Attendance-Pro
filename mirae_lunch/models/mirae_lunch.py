# -*- coding: utf-8 -*-
import json
import logging
import os
from datetime import datetime, timedelta
from struct import error as StrctError

from zk import ZK
from zk.attendance import Attendance
from zk.exception import ZKError, ZKErrorResponse

from odoo import _, api, exceptions, fields, models, registry

_logger = logging.getLogger(__name__)


class MiraeLunch(models.Model):
    _name = 'mirae.lunch'
    _description = 'Mirae Lunch Management'
    _rec_name = 'date'
    _order = 'date desc'

    date = fields.Date(default=fields.Date.today())
    ticket_ids = fields.One2many('mirae.lunch.ticket', 'base_id', 'Tickets')

    ticket_qty = fields.Integer('Ticket Quantity', compute='_compute_ticket_qty')
    used_qty = fields.Integer('Used Tickets', compute='_compute_ticket_qty')
    remain_qty = fields.Integer('Remaining Tickets', compute='_compute_ticket_qty')

    pid = fields.Char('Process ID')

    _sql_constraints = [
        ('unique_date', 'unique (date)', 'Only one data can be created per date!')
    ]

    def get_data(self, data_id=None):
        """Retrieve data (current date by default), or create a new one if not found"""
        curr_date = datetime.now() + timedelta(hours=7)

        if data_id:
            data = self.browse(data_id)
        else:
            data = self.search([('date', '=', curr_date)], limit=1)

        if not data:
            data = self.create({'date': curr_date.date()})

        return data

    def get_param(self, key: str):
        """Retrieve parameter from ir.config_parameter"""
        return self.env['ir.config_parameter'].sudo().get_param(key)

    def _update_ticket(self, data_id, res):
        """Update ticket based on captured data"""
        _logger.debug("Data: %s", res)

        # Need to do this in isolated transaction since this function is called in loop
        with registry(self.env.cr.dbname).cursor() as cr:
            env = api.Environment(cr, self.env.uid, self.env.context)

            # Load the base data & check for employee
            data = self.with_env(env).get_data(data_id)
            emp = env['hr.employee'].search([('card_id', '=', res.user_id)], limit=1)

            if not emp:
                return {
                    'cont': True,
                    'status': 'NG',
                    'title': "Employee Not Found",
                    'message': str(self.get_param('mirae_lunch.msg_emp_not_found')),
                    'ticket_qty': data.ticket_qty,
                    'used_qty': data.used_qty,
                    'remain_qty': data.remain_qty,
                }

            # Check for existing ticket & ticket usage
            exist = env['mirae.lunch.ticket'].search(
                [('base_id', '=', data.id), ('employee_id', '=', emp.id)], limit=1
            )

            if not exist:
                return {
                    'cont': True,
                    'status': 'NG',
                    'employee': emp.display_name,
                    'message': str(self.get_param('mirae_lunch.msg_no_ticket')),
                    'ticket_qty': data.ticket_qty,
                    'used_qty': data.used_qty,
                    'remain_qty': data.remain_qty,
                }

            if exist.usage_time:
                return {
                    'cont': True,
                    'status': 'NG',
                    'employee': emp.display_name,
                    'message': str(self.get_param('mirae_lunch.msg_tix_used')),
                    'ticket_qty': data.ticket_qty,
                    'used_qty': data.used_qty,
                    'remain_qty': data.remain_qty,
                }

            # Update the ticket & reload data to ensure all changes are reflected
            exist.with_env(env).write({'usage_time': res.timestamp + timedelta(hours=-7)})
            data = self.with_env(env).get_data(data_id)

            # Return the updated data
            return {
                'cont': True,
                'status': 'OK',
                'employee': emp.display_name,
                'ticket_qty': data.ticket_qty,
                'used_qty': data.used_qty,
                'remain_qty': data.remain_qty,
            }

    def _service_hour(self):
        """Load the start and end hour for the service"""
        try:
            start = int(float(self.get_param('mirae_lunch.lunch_svc_start')))
            end = int(float(self.get_param('mirae_lunch.lunch_svc_end')))

            # Set boundaries to account for invalid hours
            start = start if 0 <= start < 24 else 0
            end = end if 0 <= end < 24 else 23

            # Add one hour difference in case of same hour
            if start == end:
                end += 1

        except ValueError:
            # Default, non-edited system params
            start, end = 9, 21

        return start, end

    def _error_msg(self, title="ERROR", message="Error"):
        """Basic error message template for lunch portal service"""
        return {
            'cont': False,
            'status': 'NA',
            'title': title,
            'message': message,
            'ticket_qty': 0,
            'used_qty': 0,
            'remain_qty': 0,
        }

    def _connect_device(self):
        """Set up connection to attendance device"""
        conn = None

        ip = self.get_param('mirae_lunch.lunch_attd_ip')
        port = int(self.get_param('mirae_lunch.lunch_attd_port'))
        password = int(self.get_param('mirae_lunch.lunch_attd_password'))

        try:
            # Try with TCP connection
            zk = ZK(ip, port=port, password=password, verbose=False, force_udp=False)
            conn = zk.connect()
            conn.enable_device()
        except ZKError as e_tcp:
            _logger.error("Error while attempting to connect with TCP: %s", e_tcp)
            # Try with UDP connection
            try:
                zk = ZK(ip, port=port, password=password, verbose=False, force_udp=True)
                conn = zk.connect()
                conn.enable_device()
            except ZKError as e_udp:
                _logger.error("Error while attempting to connect with UDP: %s", e_udp)
                _logger.error("Unable to connect to device, connection aborted")

        return conn

    @api.depends('ticket_ids')
    def _compute_ticket_qty(self):
        for res in self:
            res.ticket_qty = len(res.ticket_ids.ids)
            res.used_qty = len(res.ticket_ids.filtered(lambda t: t.usage_time).ids)
            res.remain_qty = res.ticket_qty - res.used_qty

    @api.model
    def load_data(self):
        """Load initial data for current date"""
        data = self.get_data()
        return json.dumps({
            'id': data.id,
            'ticket_qty': data.ticket_qty,
            'used_qty': data.used_qty,
            'remain_qty': data.remain_qty,
        })

    @api.model
    def load_video(self):
        """Load custom video settings"""
        cust = bool(self.get_param('mirae_lunch.custom_vid'))
        data = {'custom': cust, 'type': '', 'mimetype': '', 'source': ''}

        if cust:
            data['type'] = self.get_param('mirae_lunch.video_type')

            if data['type'] == 'attachment':
                file = self.env['ir.attachment'].search(
                    [('id', '=', int(self.get_param('mirae_lunch.video_file')))]
                )

                if not file:
                    return json.dumps(data)

                data['source'] = f"/web/content/ir.attachment/{file.id}/datas"
                data['mimetype'] = file.mimetype

            if data['type'] == 'youtube':
                yt_id = self.get_param('mirae_lunch.video_yt_id')
                yt_pl = bool(self.get_param('mirae_lunch.video_yt_pl'))

                if not yt_id:
                    return json.dumps(data)

                if not yt_pl:
                    data['source'] = f"https://www.youtube.com/embed/{yt_id}?autoplay=1&mute=1&controls=0&loop=1&playlist={yt_id}"
                else:
                    data['source'] = f"https://www.youtube.com/embed?listType=playlist&list={yt_id}&autoplay=1&mute=1&controls=0&loop=1"

        return json.dumps(data)

    @api.model
    def live_capture(self):
        """Parse and yield data captured from the device"""
        data = self.get_data()
        start, end = self._service_hour()

        errors = (IndexError, StrctError, TimeoutError, ValueError, ZeroDivisionError, ZKError)

        def compare_attendance(a: Attendance, b: Attendance, curr_date=data.date) -> bool:
            if a.timestamp.date() != curr_date or a.timestamp < b.timestamp:
                return True
            return a.user_id == b.user_id and a.timestamp == b.timestamp

        _logger.info("Starting service for lunch portal...")

        # Set up connection to the device
        conn = self._connect_device()

        if conn is None:
            yield self._error_msg("Device Error", self.get_param('mirae_lunch.msg_dev_err'))
            return

        # Lock the data, unlock only after current process is properly stopped
        if data.pid:
            conn.disconnect()
            raise exceptions.ValidationError(_("Service is running or closed unexpectedly."))

        with registry(self.env.cr.dbname).cursor() as cr:
            env = api.Environment(cr, self.env.uid, self.env.context)
            data.with_env(env).write({'pid': os.getpid()})

        def service_stop(conn=conn, data=data):
            _logger.info("Stopping service for lunch portal...")

            try:
                conn.disconnect()
            except ZKError:
                _logger.warning("Unable to properly disconnect from device, leaving as is.")

            with registry(self.env.cr.dbname).cursor() as cr:
                env = api.Environment(cr, self.env.uid, self.env.context)
                data.with_env(env).write({'pid': None})

            return self._error_msg("Service Stopped", self.get_param('mirae_lunch.msg_svc_stop'))

        # Start capture
        if str(self.get_param('mirae_lunch.lunch_no_live')) == 'True':
            # Constantly recheck device for new data
            try:
                last_capture = sorted(conn.get_attendance(), key=lambda x: x.timestamp)[-1]
            except errors as e:
                _logger.error("%s: %s", type(e).__name__, e)
                last_capture = Attendance(user_id='', timestamp=datetime.now(), status=0)

            while conn.is_connect:
                # Exit the process before or after specific hours
                now = datetime.now() + timedelta(hours=7)

                if now.hour >= end or now.hour < start:
                    yield service_stop()
                    return

                try:
                    # Check latest captured data
                    res = sorted(conn.get_attendance(), key=lambda x: x.timestamp)[-1]

                    if compare_attendance(res, last_capture):
                        _logger.debug("No data")
                        continue

                    # Save the captured data
                    last_capture = res
                    yield self._update_ticket(data.id, res)

                except errors as e:
                    # Log the error, reconnect if necessary, then continue
                    _logger.error("%s: %s", type(e).__name__, e)
                    conn = conn.connect() if isinstance(e, (StrctError, ZKErrorResponse)) else conn
                    continue
        else:
            # Live capture
            for res in conn.live_capture():
                # Exit the process before or after specific hours
                now = datetime.now() + timedelta(hours=7)

                if now.hour >= end or now.hour < start:
                    yield service_stop()
                    return

                # Save the captured data
                if res is not None:
                    yield self._update_ticket(data.id, res)
                else:
                    _logger.debug("No data")

        # Ensure the connection is fully closed
        service_stop()
        return

    @api.model
    def bus_service(self):
        """Send captured data to Odoo Bus"""
        lunch = self.live_capture()
        channel = 'lunch_portal'
        for ticket in lunch:
            _logger.debug("Sending ticket data...")
            _logger.debug(ticket)
            # Need to commit since we are in a loop
            with registry(self.env.cr.dbname).cursor() as cr:
                env = api.Environment(cr, self.env.uid, self.env.context)
                env['bus.bus']._sendone(channel, 'ticket', ticket)

    @api.model
    def attd_cleanup(self):
        """Clear all attendance records in the device to prevent data bloat"""
        conn = self._connect_device()

        if conn is None:
            return False

        res = conn.clear_attendance()

        conn.disconnect()
        return res

    def autofill_ticket(self):
        """Autofill tickets with active employees"""
        self.ensure_one()
        tickets = []
        emp_lst = self.env['hr.employee'].search([('active', '=', True)])
        for emp in emp_lst:
            tickets.append((0, 0, {'base_id': self.id, 'employee_id': emp.id}))
        self.ticket_ids = tickets


class MiraeLunchTicket(models.Model):
    _name = 'mirae.lunch.ticket'
    _description = 'Mirae Lunch Ticket'

    base_id = fields.Many2one('mirae.lunch', string='Base Data')
    employee_id = fields.Many2one('hr.employee', string='Employee')
    usage_time = fields.Datetime()
    date = fields.Date(related='base_id.date', store=True)

    _sql_constraints = [
        ('single_tix', 'unique (base_id, employee_id)',
         'Only one ticket can be created per employee per day!')
    ]

    def unlink(self):
        """Prevent used ticket from being deleted"""
        for res in self:
            if res.usage_time:
                raise exceptions.ValidationError(_("Used ticket cannot be deleted."))
        return super().unlink()


class MiraeLunchMessage(models.Model):
    _name = 'mirae.lunch.message'
    _description = 'Lunch Message'

    message = fields.Char(required=True)

    @api.model
    def load_messages(self):
        """Load all messages to be displayed to employee"""
        msg = self.env['mirae.lunch.message'].search([])
        msg = [m.message for m in msg]
        return json.dumps(msg)
