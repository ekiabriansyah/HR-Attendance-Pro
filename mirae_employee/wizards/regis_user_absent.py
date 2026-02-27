from odoo import api,models,fields,_
from zk import ZK, const
from odoo.exceptions import UserError, ValidationError

class RegisUserAbsentWizard(models.TransientModel):
    _name = 'regis.user.absent'

    employee_id = fields.Many2one('hr.employee', string="Employee")
    device_ids = fields.Many2many('device.list', string="Add Device")

    @api.model
    def default_get(self, fields):
        res = super(RegisUserAbsentWizard, self).default_get(fields)
        employee = self.env['hr.employee'].browse(self.env.context.get('active_id', False))
        res['employee_id'] = employee.employee_id
        return res

    def creata_absen_fingger(self):
        # device_list = self.env['device.list'].search([('active', '=', True)])
        for rec in self.device_ids:
            ip = rec.ip
            zk = ZK(ip, port=4370, timeout=5, password=0, force_udp=False, ommit_ping=False)
            try:
                conn = zk.connect()
                conn.set_user(uid=1, name=self.name, privilege='User', password='12345678', group_id='', user_id=self.employee_number, card=0)
                conn.test_voice(index=0)
            except NameError:
                raise UserError(_("Pyzk module not Found. Please install it with 'pip3 install pyzk'."))

