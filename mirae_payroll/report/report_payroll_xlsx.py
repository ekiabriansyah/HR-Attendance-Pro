from odoo import models,_
from datetime import datetime, timedelta

class ReportPayrollXlsx(models.AbstractModel):
    _name = 'report.mirae_payroll.mirae_payroll_xlsx_report'
    _description = 'Report Attendance XLS'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, employee_ids):
        pay_id = data['form']['payroll_id'][0]
        pay_name = data['form']['payroll_id'][1]
        obj_mp = self.env['mirae.payroll'].sudo()
        payroll = obj_mp.search([('pay_id', '=', pay_id)], order="employee_id asc")
        payrol_all = obj_mp.search([], order="employee_id asc")

        sheet = workbook.add_worksheet('Detail Report Payroll')
        sheet_summary = workbook.add_worksheet('Summary Report Payroll')
        sheet2 = workbook.add_worksheet('Summary Report Payroll by Depatment')
        sheet_gabungan = workbook.add_worksheet('Uang Makan dan Rewards Report')
        header = workbook.add_format({'align': 'center','bold':False, 'bg_color': 'gray', 'border': 1})
        judul = workbook.add_format({'font_size': 20, 'align': 'center', 'bold': True})
        a = workbook.add_format({'align': 'center', 'bg_color': 'yellow', 'border': 1})
        right = workbook.add_format({'align': 'right', 'bg_color': 'yellow', 'border': 1})
        center = workbook.add_format({'align': 'center', 'border': 1})
        border = workbook.add_format({'border': 1})
        bold = workbook.add_format({'bold': True})

        row = 6
        col = 0

        sheet.merge_range('B2:E3', 'Report Detail Payroll User', judul)
        sheet.set_column(0, 0, 3)
        sheet.set_column(1, 1, 25)
        sheet.set_column(2, 2, 10)
        sheet.set_column(3, 3, 10)
        sheet.set_column(4, 4, 10)
        sheet.set_column(5, 5, 10)
        sheet.set_column(6, 6, 10)

        sheet.write(row-2, col+1, 'Payment Batch   :', bold)
        sheet.write(row-2, col+2, pay_name, bold)

        sheet.write(row, col, 'No', header)
        sheet.write(row, col+1, 'Employee', header)
        sheet.write(row, col+2, 'User ID', header)
        sheet.write(row, col+3, 'Tanggal', header)
        sheet.write(row, col+4, 'Transport', header)
        sheet.write(row, col+5, 'Meal', header)
        sheet.write(row, col+6, 'Punishment', header)
        sheet.write(row, col+7, 'Net', header)

        no, balance = 1, 0
        for employee in payroll.mapped('employee_id'):
            row +=1
            trans_user = sum(payroll.filtered(lambda x : x.employee_id.id == employee.id).mapped('transport'))
            meal_user = sum(payroll.filtered(lambda x : x.employee_id.id == employee.id).mapped('meal'))
            punish_user = sum(payroll.filtered(lambda x : x.employee_id.id == employee.id).mapped('punishment'))
            net_user = trans_user + meal_user - (punish_user)
            sheet.merge_range(row, col, row, col+3, employee.name, a)
            sheet.write(row, col+4, trans_user, right)
            sheet.write(row, col+5, meal_user, right)
            sheet.write(row, col+6, punish_user, right)
            sheet.write(row, col+7, net_user, right)
            for rec in payroll.filtered(lambda x : x.employee_id.id == employee.id).sorted(key=lambda r: r.check_in):
                row += 1
                balance = rec.transport + rec.meal - (rec.punishment)
                date_style = workbook.add_format({'text_wrap': True, 'num_format': 'dd-mm-yyyy'})
                sheet.write(row, col, no, center)
                sheet.write(row, col+1, rec.employee_id.name, border)
                sheet.write(row, col+2, rec.employee_id.employee_number, border)
                sheet.write(row, col+3, rec.check_in+timedelta(hours=7), date_style)
                sheet.write(row, col+4, rec.transport, border)
                sheet.write(row, col+5, rec.meal, border)
                sheet.write(row, col+6, rec.punishment, border)
                sheet.write(row, col+7, balance, border)

                no = no+1
        # =====================================================================================
        row2 = 4
        col2 = 0
        sheet_summary.set_column(0, 0, 5)
        sheet_summary.set_column(1, 1, 25)
        sheet_summary.set_column(2, 2, 15)
        sheet_summary.set_column(3, 3, 15)
        sheet_summary.set_column(4, 4, 15)
        sheet_summary.set_column(5, 5, 15)
        sheet_summary.set_column(6, 6, 15)
        sheet_summary.set_column(7, 7, 15)
        sheet_summary.set_column(8, 8, 25)

        sheet_summary.write(row2, col2, 'No', header)
        sheet_summary.write(row2, col2+1, 'Employee', header)
        sheet_summary.write(row2, col2+2, 'User ID', header)
        sheet_summary.write(row2, col2+3, 'Total Transport', header)
        sheet_summary.write(row2, col2+4, 'Total Meal', header)
        sheet_summary.write(row2, col2+5, 'Total Punishment', header)
        sheet_summary.write(row2, col2+6, 'Total', header)
        sheet_summary.write(row2, col2+7, 'Rewards', header)
        sheet_summary.write(row2, col2+8, 'Total UMP dan Rewards', header)
        noo = 1
        for dep in self.env['hr.department'].search([]):
            row2 +=1
            sheet_summary.merge_range(row2, col2, row2, col2+8, dep.name, a)
            for employee in payroll.filtered(lambda x : x.employee_id.department_id.id == dep.id).mapped('employee_id'):
                row2 += 1
                transport = sum(payroll.filtered(lambda x : x.employee_id.id == employee.id).mapped('transport'))
                meal = sum(payroll.filtered(lambda x : x.employee_id.id == employee.id).mapped('meal'))
                punishment = sum(payroll.filtered(lambda x : x.employee_id.id == employee.id).mapped('punishment'))
                net = (transport + meal) - punishment
                sheet_summary.write(row2, col2, noo, center)
                sheet_summary.write(row2, col2+1, employee.name, border)
                sheet_summary.write(row2, col2+2, employee.employee_number, border)
                sheet_summary.write(row2, col2+3, transport, border)
                sheet_summary.write(row2, col2+4, meal, border)
                sheet_summary.write(row2, col2+5, punishment, border)
                sheet_summary.write(row2, col2+6, net, border)
                for pay in payroll.filtered(lambda x: x.employee_id.id == employee.id):
                    rewar = self.env['mirae.pay.craft'].search([('employee_id', '=', pay.employee_id.id), ('date_from', '=', pay.pay_id.from_date), ('date_to', '=', pay.pay_id.to_date)])
                    if rewar:
                        for rwd in rewar:
                            rewards = rwd.nominal
                            sheet_summary.write(row2, col2+7, rwd.nominal, border)
                    else:
                        rewards = 0
                        sheet_summary.write(row2, col2+7, rewards, border)
                net = net + rewards
                sheet_summary.write(row2, col2+8, net, border)
                noo = noo+1

        # =====================================================================================
        row2 = 4
        col2 = 0

        sheet2.set_column(0, 0, 5)
        sheet2.set_column(1, 1, 25)
        sheet2.set_column(2, 2, 20)
        sheet2.set_column(3, 3, 20)
        sheet2.set_column(4, 4, 20)

        sheet2.write(row2, col2, 'No', header)
        sheet2.write(row2, col2+1, 'Department Name', header)
        sheet2.write(row2, col2+2, 'Total Transport', header)
        sheet2.write(row2, col2+3, 'Total Meal', header)
        sheet2.write(row2, col2+4, 'Total Punishment', header)
        sheet2.write(row2, col2+5, 'Total Net', header)
        noo = 1
        all_total = 0
        for dep in payroll.mapped('department_id'):
            row2 += 1
            trans_depart = sum(payroll.filtered(lambda x : x.department_id.id == dep.id).mapped('transport'))
            meal_depart = sum(payroll.filtered(lambda x : x.department_id.id == dep.id).mapped('meal'))
            punish_depart = sum(payroll.filtered(lambda x : x.department_id.id == dep.id).mapped('punishment'))
            balance_depart = trans_depart + meal_depart - (punish_depart)
            all_total += (trans_depart+meal_depart)-punish_depart
            sheet2.write(row2, col2, noo, center)
            sheet2.write(row2, col2+1, dep.name, border)
            sheet2.write(row2, col2+2, trans_depart, border)
            sheet2.write(row2, col2+3, meal_depart, border)
            sheet2.write(row2, col2+4, punish_depart, border)
            sheet2.write(row2, col2+5, balance_depart, border)
            noo = noo+1
        sheet2.merge_range(row2, col2, row2, col2+4, "Total", a)
        sheet2.write(row2, col2+5, "", border)

        # =============================================================
        row2 = 4
        col2 = 0
        sheet_gabungan.set_column(0, 0, 5)
        sheet_gabungan.set_column(1, 1, 25)
        sheet_gabungan.set_column(2, 2, 20)
        sheet_gabungan.set_column(3, 3, 20)
        sheet_gabungan.set_column(4, 4, 20)

        sheet_gabungan.write(row2, col2, 'No', header)
        sheet_gabungan.write(row2, col2+1, 'Employee', header)
        sheet_gabungan.write(row2, col2+2, 'Total Uang Makan', header)
        sheet_gabungan.write(row2, col2+3, 'Total Rewards', header)
        sheet_gabungan.write(row2, col2+4, 'Total', header)
        ump, rewards, net = 0,0,0
        noo = 1
        for employee in payroll.mapped('employee_id').sorted(lambda r: r.name):
            row2 += 1
            transport = sum(payroll.filtered(lambda x : x.employee_id.id == employee.id).mapped('transport'))
            meal = sum(payroll.filtered(lambda x : x.employee_id.id == employee.id).mapped('meal'))
            punishment = sum(payroll.filtered(lambda x : x.employee_id.id == employee.id).mapped('punishment'))
            ump = (transport + meal) - punishment
            sheet_gabungan.write(row2, col2, noo, center)
            sheet_gabungan.write(row2, col2+1, employee.name, border)
            sheet_gabungan.write(row2, col2+2, ump, border)
            for pay in payroll.filtered(lambda x: x.employee_id.id == employee.id):
                rewar = self.env['mirae.pay.craft'].search([('employee_id', '=', pay.employee_id.id), ('date_from', '=', pay.pay_id.from_date), ('date_to', '=', pay.pay_id.to_date)])
                if rewar:
                    for rwd in rewar:
                        rewards = rwd.nominal
                        sheet_gabungan.write(row2, col2+3, rwd.nominal, border)
                else:
                    rewards = 0
                    sheet_gabungan.write(row2, col2+3, rewards, border)
            net = ump + rewards
            sheet_gabungan.write(row2, col2+4, net, border)
            noo = noo+1