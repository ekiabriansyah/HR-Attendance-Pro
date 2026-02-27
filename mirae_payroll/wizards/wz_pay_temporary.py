from odoo import api,models,fields,_
from odoo.exceptions import ValidationError
from datetime import datetime, date

class WzPayTemporary(models.TransientModel):
    _name = 'wz.pay.temporary'

    start_date = fields.Date()
    end_date = fields.Date()

    # def generate_view_all(self):
    #     start = self.start_date
    #     end = self.end_date
    #     allowance_transport = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.allowance_transport')
    #     allowance_meal = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.allowance_meal')
    #     meal = float(allowance_meal)
    #     transport = float(allowance_transport)
    #     attendance = self.env['hr.attendance'].search([('isdate', '>=', start), ('isdate', '<=', end), ('employee_id.staff', '=', True)])
    #     pay_temporary = self.env['mirae.pay.temporary'].search([])
    #     if pay_temporary:
    #         pay_temporary.unlink()
    #     if attendance:
    #         for rec in attendance.filtered(lambda x : x.check_in or x.check_out):
    #             pay_temporary.create({
    #                 'start': start,
    #                 'end' : end,
    #                 'employee_id': rec.employee_id.id,
    #                 'check_in': rec.check_in,
    #                 'check_out': rec.check_out,
    #                 'balance_hours': rec.balance_hours,
    #                 'meal': meal,
    #                 'transport': transport
    #             })

    #         return{
    #             'name': _('List Payroll'),
    #             'res_model': 'mirae.pay.temporary',
    #             'type': 'ir.actions.client',
    #             'tag': 'reload',
    #             'context':{
    #                 'group_by': ['employee_id']
    #             }
    #         }

    # def generate_view_ispay(self):
    #     start = self.start_date
    #     end = self.end_date
    #     allowance_transport = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.allowance_transport')
    #     allowance_meal = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.allowance_meal')
    #     meal = float(allowance_meal)
    #     transport = float(allowance_transport)
    #     attendance = self.env['hr.attendance'].search([('employee_id.staff', '=', True), ('isdate', '>=', start), ('isdate', '<=', end), ('ispay', '=', True)])
    #     pay_temporary = self.env['mirae.pay.temporary'].search([])
    #     if pay_temporary:
    #         pay_temporary.unlink()
    #     if attendance:
    #         for rec in attendance.filtered(lambda x : x.check_in or x.check_out):
    #             pay_temporary.create({
    #                 'start': start,
    #                 'end' : end,
    #                 'employee_id': rec.employee_id.id,
    #                 'check_in': rec.check_in,
    #                 'check_out': rec.check_out,
    #                 'balance_hours': rec.balance_hours,
    #                 'meal': meal,
    #                 'transport': transport
    #             })

    #         return{
    #             'name': _('List Payroll'),
    #             'res_model': 'mirae.pay.temporary',
    #             'type': 'ir.actions.client',
    #             'tag': 'reload',
    #             'context':{
    #                 'group_by': ['employee_id']
    #             }
    #         }

    def generate_view_is_not_pay(self):
        start = self.start_date
        end = self.end_date
        allowance_transport = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.allowance_transport')
        allowance_meal = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.allowance_meal')
        meal = float(allowance_meal)
        transport = float(allowance_transport)
        meal_fix = 0
        transport_fix = 0
        attendance = self.env['hr.attendance'].search([('employee_id.staff', '=', True), ('isdate', '>=', start),
                                                       ('isdate', '<=', end), ('ispay', '=', False)])
        # pending_attendance = self.env['hr.attendance'].search([('employee_id.staff', '=', True), ('ispay', '=', False)])
        pay_temporary = self.env['mirae.pay.temporary'].search([])
        if pay_temporary:
            pay_temporary.unlink()
        if attendance:
            for rec in attendance.filtered(lambda x : x.check_in and x.check_out):
                if round(rec.worked_hours) <= 3.59 and rec.status == False:
                    meal_fix = 0
                    transport_fix = 0
                else:
                    if rec.employee_id.dif_staff:
                        meal_fix = rec.employee_id.uang_makan
                        transport_fix = rec.employee_id.uang_transport
                    else:
                        meal_fix = meal
                        transport_fix = transport
                pay_temporary.create({
                    'start': start,
                    'end' : end,
                    'employee_id': rec.employee_id.id,
                    'check_in': rec.check_in,
                    'check_out': rec.check_out,
                    'balance_hours': rec.balance_hours,
                    'meal': meal_fix,
                    'transport': transport_fix
                })

            # if pending_attendance:
            #     for pen in pending_attendance.filtered(lambda x : x.check_in and x.check_out and x.isdate.year == date.today().year
            #                                            and x.isdate < self.start_date):
            #         if round(pen.worked_hours) <= 3.59 and pen.status == False:
            #             meal_fix = 0
            #             transport_fix = 0
            #         else:
            #             if pen.employee_id.dif_staff:
            #                 meal_fix = pen.employee_id.uang_makan
            #                 transport_fix = pen.employee_id.uang_transport
            #             else:
            #                 meal_fix = meal
            #                 transport_fix = transport
            #         pay_temporary.create({
            #             'start': start,
            #             'end' : end,
            #             'employee_id': pen.employee_id.id,
            #             'check_in': pen.check_in,
            #             'check_out': pen.check_out,
            #             'balance_hours': pen.balance_hours,
            #             'meal': meal_fix,
            #             'transport': transport_fix
            #         })

        return{
            'name': _('List Payroll'),
            'res_model': 'mirae.pay.temporary',
            'type': 'ir.actions.client',
            'tag': 'reload',
            'context':{
                'group_by': ['employee_id']
            }
        }