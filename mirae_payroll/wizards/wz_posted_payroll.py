from odoo import api,models,fields, tools, _
from odoo.exceptions import ValidationError
from datetime import datetime, time
from datetime import datetime, timedelta, date
import babel

class WzPostedPayroll(models.TransientModel):
    _name = 'wz.posted.payroll'

    def _get_domain(self):
        mpt = self.env['mirae.pay.temporary'].search([])
        # employee = self.env['hr.employee'].search([('id', 'in', mpt.employee_id.ids)])
        return [('id', 'in', mpt.employee_id.ids)]

    employee_ids = fields.Many2many('hr.employee', 'emp', string="Employee Ids", domain=_get_domain)
    start = fields.Date(readonly=True)
    end = fields.Date(readonly=True)
    all_employee = fields.Boolean('All Employee', default=True)


    @api.model
    def default_get(self, fields):
        res = super(WzPostedPayroll, self).default_get(fields)
        mpt = self.env['mirae.pay.temporary'].search([])
        # employee_ids = []
        if mpt:
            # if self.all_employee == True:
            start = mpt.mapped("start")
            end = mpt.mapped("end")
            # employee_ids += mpt.employee_id.ids
        else:
            raise ValidationError(_("No data"))
        # res['employee_ids'] = [(6,0, employee_ids)]
        res['start'] = start[0]
        res['end'] = end[0]
        return res

    @api.onchange('all_employee')
    def _onchange_all_product(self):
        mpt = self.env['mirae.pay.temporary'].search([])
        if self.all_employee:
            employee_ids = self.env['hr.employee'].search([('id', 'in', mpt.employee_id.ids)]).ids
            self.employee_ids = [(6,0, employee_ids)]
        else:
            self.employee_ids = False

    def posted(self):
        attendance = self.env['hr.attendance'].search([('employee_id.staff', '=', True), ('isdate', '>=', self.start), ('isdate', '<=', self.end), ('ispay', '=', True)])
        attendance_write = self.env['hr.attendance'].search([('employee_id.staff', '=', True), ('isdate', '>=', self.start), ('isdate', '<=', self.end), ('ispay', '=', False)])
        if not attendance:
            mirae = self.env['mirae.payroll']
            # mirae_summary = self.env['mirae.payroll.summary']
            mpt = self.env['mirae.pay.temporary'].search([])
            # meal, transport, punishment = 0, 0, 0
            for rec in mpt:
                mirae.create({
                    'employee_id': rec.employee_id.id,
                    'check_in': rec.check_in,
                    'check_out': rec.check_out,
                    'balance_hours': rec.balance_hours,
                    'meal': rec.meal,
                    'punishment':rec.punishment,
                    'transport': rec.transport,
                    'start': self.start,
                    'end': self.end,
                })
            self.create_batch()
            pos = attendance_write.filtered(lambda x : x.check_in and x.check_out)
            if pos:
                pos.write({'ispay': True})
            return{
                'name': _('Payroll'),
                'view_mode': 'list',
                'view_id': self.env.ref('mirae_payroll.mirae_payroll_tree').id,
                'res_model': 'mirae.payroll',
                'type': 'ir.actions.act_window',
                'context':{
                    'group_by': ['pay_id','employee_id']
                }
            }
        else:
            raise ValidationError(_("Attendance is paid"))

    def create_batch(self):
        name =self.env['ir.sequence'].next_by_code('sequence.batch.payroll')
        mp = self.env['mirae.payroll'].search([('start', '=', self.start), ('end', '=', self.end)])
        pay_run = self.env['mirae.payroll.run']
        pay_run.create({
            'name' : name + str(self.start) +" - "+str(self.end),
            'from_date': self.start,
            'to_date': self.end,
            'pay_ids': mp.ids,
        })
