from odoo import models
from datetime import datetime


class ReportJatahCutiXls(models.AbstractModel):
    _name = 'report.mirae_reports.mirae_report_jatah_cuti_xls'
    _description = 'Report Jatah Cuti'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, employee_ids):
        employee_ids = data['form']['employee_ids']
        from_dt = data['form']['from_date']
        to_dt = data['form']['to_date']
        employee = self.env['hr.employee'].sudo()
        
        start_date = datetime.strptime(from_dt, '%Y-%m-%d').date()
        end_date = datetime.strptime(to_dt, '%Y-%m-%d').date()
        print('======== from_dt', start_date)
        print('======== to_dt', end_date)    

        filter_employee = employee.search([('id', 'in', employee_ids)])
        leave_allocation = self.env['hr.leave.allocation'].search([('state', '=', 'validate')])
        leave = self.env['hr.leave'].search([('state', '=', 'validate')])
        type_leave = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.type_leave')
        type_id = int(type_leave)

        # Set format excel
        sheet_all = workbook.add_worksheet('Report Jatah Cuti All')
        # sheet_kurang = workbook.add_worksheet('Report Jatah Cuti Minus')
        # sheet_lebih = workbook.add_worksheet('Report Jatah Cuti Plus')

        header = workbook.add_format({'align': 'center','bold':True, 'bg_color': '#7FB3D5', 'border': 1})
        border = workbook.add_format({'border': 1, 'align': 'center'})
        border_color = workbook.add_format({'border': 1, 'align': 'center', 'bg_color': '#FFC300'})
        date_style_border = workbook.add_format({'border': 1, 'text_wrap': True, 'num_format': 'dd-mm-yyyy'})

        row = 4
        col = 0

        sheet_all.set_column(0, 0, 20)
        sheet_all.set_column(1, 1, 55)
        sheet_all.set_column(8, 8, 20)
        # sheet_all.set_column(7, 7, 25)

        sheet_all.write(row, col, 'Tanggal', header)
        sheet_all.write(row + 1, col, '', header)
        sheet_all.write(row, col + 1, 'Description', header)
        sheet_all.write(row + 1, col + 1, '', header)
        sheet_all.merge_range(row, col + 2, row, col + 3, 'Allocation', header)
        sheet_all.write(row + 1, col + 2, 'Hours', header)
        sheet_all.write(row + 1, col + 3, 'Days', header)
        sheet_all.merge_range(row, col + 4, row, col + 5, 'Time Off', header)
        sheet_all.write(row + 1, col + 4, 'Hours', header)
        sheet_all.write(row + 1, col + 5, 'Days', header)
        sheet_all.merge_range(row, col + 6, row, col + 7, 'Balance', header)
        sheet_all.write(row + 1, col + 6, 'Hours', header)
        sheet_all.write(row + 1, col + 7, 'Days', header)
        # sheet_all.merge_range(row, col + 7, row, col + 8, 'Net', header)
        # sheet_all.write(row + 1, col + 7, 'Hours', header)
        # sheet_all.write(row + 1, col + 8, 'Days', header)

        row = 5
        jatah_manual, jatah_run, balance, balance_days = 0, 0, 0, 0
        count_plus_weekdays, hasil_mod_8, residu, residu_days = 0, 0, 0, 0
        for emp in filter_employee:
            row += 1

            sheet_all.merge_range(row, col, row, col + 7, emp.name, border_color)
            text_sisa = ''
            balance, balance_days, count_plus_weekdays, hasil_mod_8 = 0, 0, 0, 0

            emp_alloc = leave_allocation.filtered(
                lambda x, emp=emp: x.employee_id.id == emp.id
                and x.holiday_status_id.id == type_id
                and x.date_from >= start_date 
            ).sorted(key=lambda r: r.date_from)

            for rec in emp_alloc:
                row += 1
                jatah_manual = rec.number_of_days * 9

                if jatah_manual == 9 or rec.number_of_days == 1:
                    jatah_manual = rec.number_of_days
                else:
                    jatah_manual = rec.number_of_days / 0.125

                if jatah_manual > 8 :
                    jatah_run = jatah_manual / 9
                else:
                    jatah_run = 0
                    count_plus_weekdays += jatah_manual

                if count_plus_weekdays % 8 == 0 and count_plus_weekdays > 0:
                    hasil_mod_8 = 1
                    jatah_run = jatah_run + hasil_mod_8
                    count_plus_weekdays = 0
                elif count_plus_weekdays >= 9 and count_plus_weekdays % 8 != 0:
                    hasil_mod_8 = int(count_plus_weekdays / 8)
                    jatah_run = jatah_run + hasil_mod_8
                    count_plus_weekdays = count_plus_weekdays - 8
                # elif count_plus_weekdays >= 5 and count_plus_weekdays <= 7:
                #     hasil_mod_8 = 1
                #     jatah_run = jatah_run + hasil_mod_8
                #     count_plus_weekdays = 0

                balance += jatah_manual
                balance_days += jatah_run
                text_sisa = str(int(balance_days)) + ' Days' + '  ' + str(int(abs(balance) % 9)) + ' Hours'

                sheet_all.write(row, col, rec.date_from, date_style_border)
                sheet_all.write(row, col + 1, rec.name, border)
                sheet_all.write(row, col + 2, jatah_manual, border)
                sheet_all.write(row, col + 3, jatah_run, border)
                sheet_all.write(row, col + 4, 0, border)
                sheet_all.write(row, col + 5, 0, border)
                sheet_all.write(row, col + 6, balance, border)
                sheet_all.write(row, col + 7, balance_days, border)

            residu = count_plus_weekdays
            residu_days = int(balance_days)
            text_sisa = str(residu_days) + ' Days' + '  ' + str(residu) + ' Hours'
            sheet_all.write(row, col + 8, text_sisa, border_color)

            emp_leave = leave.filtered(
                lambda x, emp=emp: x.employee_id.id == emp.id
                and x.holiday_status_id.id == type_id
                and x.request_date_from >= start_date 
                # and x.date_to.date() <= end_date
            ).sorted(key=lambda r: r.request_date_from)

            if emp_leave:
                balance, balance_days, count_plus_weekdays, hasil_mod_8 = 0, 0, 0, 0

            for lev in emp_leave:
                if lev.request_unit_hours and lev.number_of_days < 1:
                    jatah_manual = lev.number_of_days * 8
                    jatah_run = 0
                    count_plus_weekdays += jatah_manual
                elif not lev.request_unit_hours:
                    jatah_manual = lev.number_of_days * 9
                    jatah_run = jatah_manual / 9
                elif lev.request_unit_hours and lev.number_of_days == 1:
                    jatah_manual = lev.number_of_days / 0.125
                    jatah_run = jatah_manual / 8

                if count_plus_weekdays % 8 == 0 and count_plus_weekdays > 0:
                    hasil_mod_8 = 1
                    jatah_run = jatah_run + hasil_mod_8
                    count_plus_weekdays = 0
                elif count_plus_weekdays >= 9 and count_plus_weekdays % 8 != 0:
                    hasil_mod_8 = int(count_plus_weekdays / 8)
                    jatah_run = jatah_run + hasil_mod_8
                    count_plus_weekdays = count_plus_weekdays - 8
                # elif count_plus_weekdays >= 5 and count_plus_weekdays <= 7:
                #     hasil_mod_8 = 1
                #     jatah_run = jatah_run + hasil_mod_8
                #     count_plus_weekdays = 0

                row += 1
                balance -= jatah_manual
                balance_days -= jatah_run

                text_sisa = str(int(balance_days)) + ' Days' + '  ' + str(int(abs(balance) % 9)) + ' Hours'

                sheet_all.write(row, col, lev.request_date_from, date_style_border)
                sheet_all.write(row, col + 1, lev.name, border)
                sheet_all.write(row, col + 2, 0, border)
                sheet_all.write(row, col + 3, 0, border)
                sheet_all.write(row, col + 4, jatah_manual, border)
                sheet_all.write(row, col + 5, jatah_run, border)
                sheet_all.write(row, col + 6, balance, border)
                sheet_all.write(row, col + 7, balance_days, border)

            residu = count_plus_weekdays
            residu_days = balance_days
            text_sisa = str(residu_days) + ' Days' + '  ' + str(residu) + ' Hours'
            sheet_all.write(row, col + 8, text_sisa, border_color)
