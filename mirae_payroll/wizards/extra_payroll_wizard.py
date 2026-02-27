# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class ExtraPayrollWizard(models.TransientModel):
    _name = 'extra.payroll.wizard'
    _description = 'Extra Payroll'

    payroll_id = fields.Many2one('mirae.payroll.run', string='Payroll Batch', required=True,
                                 help="Payroll Batch to merge the newly created payrolls.")
    employee_ids = fields.One2many('extra.payroll.employee', 'wizard_id', string='employee')

    def create_payroll(self):
        """Create new payrolls and add them to the selected Payroll Batch."""
        conf = self.env['ir.config_parameter'].sudo()
        base_meal = float(conf.get_param('mirae_attendance.allowance_meal'))
        base_trans = float(conf.get_param('mirae_attendance.allowance_transport'))
        punishment = float(conf.get_param('mirae_attendance.punishment'))

        def _calc_balance(hour):
            hour = round(float(hour), 2)
            match hour:
                case hour if -0.10 > hour > -1.10:
                    balance = 1
                case hour if -1.10 > hour > -2.10:
                    balance = 2
                case hour if -2.10 > hour > -3.10:
                    balance = 3
                case hour if -3.10 > hour > -4.10:
                    balance = 4
                case hour if -4.10 > hour > -5.10:
                    balance = 5
                case hour if -5.10 > hour > -6.10:
                    balance = 6
                case hour if -6.10 > hour > -7.10:
                    balance = 7
                case hour if -7.10 > hour > -8.10:
                    balance = 8
                case _:
                    balance = 0
            return balance

        if not self.employee_ids:
            raise UserError(_("At least one line should be filled."))

        for rec in self.employee_ids.mapped('attendance_id'):
            emp = rec.employee_id

            if rec.ispay:
                raise ValidationError(_(
                    "Attendance for %s on %s is already paid!",
                    emp.name, rec.isdate.strftime('%Y-%m-%d')
                ))

            if not rec.check_in or not rec.check_out:
                raise ValidationError(_(
                    "Check In or Check Out time for %s on %s is empty!\n"
                    "Please resolve the issue first before adding it to payroll.",
                    emp.name, rec.isdate.strftime('%Y-%m-%d')
                ))

            if round(rec.worked_hours) <= 3.59 and rec.status is False:
                meal = 0
                transport = 0
            else:
                meal = emp.uang_makan if emp.dif_staff else base_meal
                transport = emp.uang_transport if emp.dif_staff else base_trans

            pay = self.env['mirae.payroll'].create({
                'employee_id': emp.id,
                'check_in': rec.check_in,
                'check_out': rec.check_out,
                'balance_hours': rec.balance_hours,
                'meal': meal,
                'transport': transport,
                'punishment': punishment * _calc_balance(rec.balance_hours),
                'start': self.payroll_id.from_date,
                'end': self.payroll_id.to_date,
            })

            self.payroll_id.write({'pay_ids': [(4, pay.id)]})
            rec.write({'ispay': True})

        return {'type': 'ir.actions.client', 'tag': 'reload'}


class ExtraPayrollEmployee(models.TransientModel):
    _name = 'extra.payroll.employee'
    _description = 'Extra Payroll - Employee'

    @api.depends('employee_id')
    def _compute_attendance_ids(self):
        self.ensure_one()
        self.attendance_id = None
        self.allowed_attd_ids = self.env['hr.attendance'].search([
            ('employee_id', '=', self.employee_id.id), ('ispay', '=', False)
        ])

    wizard_id = fields.Many2one('extra.payroll.wizard', required=True, ondelete='cascade')
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True,
                                  domain="[('staff', '=', True)]")

    allowed_attd_ids = fields.Many2many('hr.attendance', compute="_compute_attendance_ids")
    attendance_id = fields.Many2one('hr.attendance', string='Attendance', required=True,
                                    domain="[('id', 'in', allowed_attd_ids)]")

    def write(self, vals):
        """Ensure attendance is not empty when passed around."""
        if not vals.get('attendance_id', False):
            vals['attendance_id'] = self.attendance_id.id
        res = super().write(vals)
        return res


class HrAttendance(models.Model):
    _inherit = 'hr.attendance'
    _rec_names_search = ['employee_id', 'check_in', 'check_out']
