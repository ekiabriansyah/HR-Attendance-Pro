from odoo import models,_
from datetime import datetime, timedelta

class ReportRewardsXlsx(models.AbstractModel):
    _name = 'report.mirae_payroll.mirae_rewards_xlsx_report'
    _description = 'Report Rewards XLS'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, employee_ids):
        rew_id = data['form']['rewards_id'][0]
        obj_mp = self.env['mirae.pay.craft'].sudo()
        rewards = obj_mp.search([('pay_reward_id', '=', rew_id)], order="employee_id asc")
        attendance = self.env['hr.attendance'].search([], order="isdate asc")

        sheet = workbook.add_worksheet('Detail Report Rewards')
        sheet2 = workbook.add_worksheet('Summary Report Rewards')
        header = workbook.add_format({'align': 'center','bold':False, 'bg_color': 'gray', 'border': 1})
        a = workbook.add_format({'align': 'center', 'bg_color': 'yellow', 'border': 1})
        center = workbook.add_format({'align': 'center', 'border': 1})
        border = workbook.add_format({'border': 1})

        row, row2 = 6, 6
        col, col2 = 0,0

        sheet.set_column(0, 0, 3)
        sheet.set_column(1, 1, 25)
        sheet.set_column(2, 2, 10)
        sheet.set_column(3, 3, 25)
        sheet.set_column(4, 4, 25)

        sheet2.set_column(0, 0, 3)
        sheet2.set_column(1, 1, 25)
        sheet2.set_column(2, 2, 10)

        sheet.write(row, col, 'No', header)
        sheet.write(row, col+1, 'Employee', header)
        sheet.write(row, col+2, 'User ID', header)
        sheet.write(row, col+3, 'Check In', header)
        sheet.write(row, col+4, 'Check Out', header)

        sheet2.write(row2, col2, 'No', header)
        sheet2.write(row2, col2+1, 'Employee', header)
        sheet2.write(row2, col2+2, 'Department', header)
        sheet2.write(row2, col2+3, 'Nominal', header)

        no, no2 = 1, 1
        total = sum(rewards.mapped('nominal'))
        for rec in rewards:
            row +=1
            row2 +=1
            sheet.merge_range(row, col, row, col+4, rec.employee_id.name, a)
            sheet2.write(row2, col2, no2, center)
            sheet2.write(row2, col2+1, rec.employee_id.name, border)
            sheet2.write(row2, col2+2, rec.employee_id.department_id.name, border)
            sheet2.write(row2, col2+3, rec.nominal, border)
            no2 = no2+1
            for att in attendance.filtered(lambda x: x.employee_id.id == rec.employee_id.id and 
                                        x.isdate >= rec.date_from and x.isdate <= rec.date_to
                                        and x.check_in and x.check_out):
                row +=1
                check_in = str((att.check_in + timedelta(hours=7)).strftime('%Y-%m-%d %H:%M:%S'))
                check_out = str((att.check_out + timedelta(hours=7)).strftime('%Y-%m-%d %H:%M:%S'))
                sheet.write(row, col, no, center)
                sheet.write(row, col+1, att.employee_id.name, border)
                sheet.write(row, col+2, att.employee_id.employee_number, border)
                sheet.write(row, col+3, check_in, border)
                sheet.write(row, col+4, check_out, border)

                no = no+1
        
        row2 +=1
        sheet2.merge_range(row2, col2, row2, col2+2, "Total", a)
        sheet2.write(row2, col2+3, total, a)