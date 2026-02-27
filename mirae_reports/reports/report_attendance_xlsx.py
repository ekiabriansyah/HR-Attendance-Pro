from odoo import models,_
from datetime import datetime, timedelta, date

class ReportAttendanceDetailXls(models.AbstractModel):
    _name = 'report.mirae_reports.mirae_report_attendance_detail_xls'
    _description = 'Report Attendance Detail'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, employee_ids):
        start_date = data['form']['date_from']
        end_date = data['form']['date_to']
        employee_ids = data['form']['employee_ids']
        type_report = data['form']['type_report']
        departmant_id = data['form']['departmant_id']
        employee = self.env['hr.employee'].sudo()

        filter_employee = employee.search([('id', 'in', employee_ids)])
        type_leave = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.type_leave')
        type_id = int(type_leave)
        pub_holiday = self.env['resource.calendar.leaves'].search([('resource_id', '=', False)])
        
        # Set format excel
        judul = workbook.add_format({'font_size': 20, 'align': 'center', 'bold': True})
        header = workbook.add_format({'align': 'center','bold':False, 'bg_color': 'white', 'border': 1})
        weekday = workbook.add_format({'align': 'center','bold':False, 'bg_color': 'white', 'border': 1})
        weekend = workbook.add_format({'align': 'center','bold':False, 'bg_color': 'gray', 'border': 1})
        bold = workbook.add_format({'align': 'left','bold':False,})
        text_left = workbook.add_format({'align': 'left', 'border': 1})
        text_center = workbook.add_format({'align': 'center', 'border': 1})
        date_style_border = workbook.add_format({'align': 'center', 'border': 1, 'text_wrap': True, 'num_format': 'dd-mm-yyyy'})
        p = workbook.add_format({'align': 'center', 'bg_color': '#3ADF00', 'border': 1})
        d = workbook.add_format({'align': 'center', 'bg_color': '#0000FF', 'border': 1})
        o = workbook.add_format({'align': 'center', 'bg_color': '#81DAF5', 'border': 1})
        a = workbook.add_format({'align': 'center', 'bg_color': '#FF0000', 'border': 1})
        g = workbook.add_format({'align': 'center', 'bg_color': 'gray', 'border': 1})

        if type_report=='attendance':
            sheet = workbook.add_worksheet('Report Detail Attendance')
            date_from = datetime.strptime(start_date, '%Y-%m-%d').date()
            date_to = datetime.strptime(end_date, '%Y-%m-%d').date()
            row = 4
            col = 0
            sheet.merge_range('B2:J3', 'Attendance Report  '+str(date_from)+' - '+str(date_to), judul)
            sheet.merge_range('A5:A6', 'Employee', header)
            sheet.set_column(0, 0, 25)

            days_all = int((date_to - date_from).days)

            # Headers
            weekday_count = 0.0
            tanggal, presentase = 0,0
            while tanggal <= days_all:
                dates = (date_from + timedelta(days=tanggal))
                tanggal +=1
                col +=1
                isdays = dates.strftime("%a")
                ismont = dates.strftime('%b')
                if dates.weekday() not in [5,6]:
                    weekday_count += 1
                    sheet.write(row, col, str(dates.day)+"-"+ismont, weekday)
                    sheet.write(row+1, col, isdays, weekday)
                else :
                    sheet.write(row, col, str(dates.day)+"-"+ismont, weekend)
                    sheet.write(row+1, col, isdays, weekend)
            else:
                sheet.merge_range(row, col+1, row, col+5, 'Total Not Present', header)
                sheet.write(row+1, col+1, 'Alpa', header)
                sheet.write(row+1, col+2, 'Sakit', header)
                sheet.write(row+1, col+3, 'Izin', header)
                sheet.write(row+1, col+4, 'Total', header)
                sheet.write(row+1, col+5, 'Presentase', header)
                # sheet.set_column(col+1, col+1, 20)
                # sheet.set_column(col+2, col+2, 20)
                row, col = 5,0
                all_sakit, all_alpa, all_izin, all_total = 0,0,0,0
                for rec in filter_employee:
                    row += 1
                    sheet.write(row, col, rec.name, text_left)
                    tanggal_check, sum_alpa, sum_sakit, sum_izin, sum_all = 0,0,0,0,0
                    while tanggal_check <= days_all:
                        dates_name = (date_from + timedelta(days=tanggal_check))
                        tanggal_check +=1
                        col +=1
                        if rec.attendance_ids.filtered(lambda x : x.isdate == dates_name and x.isdate <= date_to and x.status != 'dinas'
                                                    and dates_name.weekday() not in [5, 6] and x.check_in and x.check_out and not pub_holiday.filtered(lambda x : x.date_from.date() == dates_name)):
                            sheet.write(row, col, "P", p)
                        elif rec.attendance_ids.filtered(lambda x : x.isdate == dates_name and x.isdate <= date_to and x.status == 'dinas'
                                                    and dates_name.weekday() not in [5, 6] and x.check_in and x.check_out):
                            sheet.write(row, col, "P", d)
                        elif rec.attendance_ids.filtered(lambda x : x.isdate == dates_name and x.isdate <= date_to
                                                    and dates_name.weekday() in [5, 6] and x.check_in and x.check_out):
                            sheet.write(row, col, "P", o)
                        elif rec.attendance_ids.filtered(lambda x : x.isdate == dates_name and x.isdate <= date_to
                                                    and pub_holiday.filtered(lambda x : x.date_from.date() == dates_name) and x.check_in and x.check_out):
                            sheet.write(row, col, "P", o)
                        # elif rec.attendance_ids.filtered(lambda x : x.isdate >= date_from and x.isdate <= date_to
                        #                                and dates_name.weekday() in [5, 6] and not x.check_in and not x.check_out):
                        #     sheet.write(row, col, "", g)
                        # elif rec.attendance_ids.filtered(lambda x : x.isdate == dates_name and x.isdate <= date_to and dates_name.weekday() not in [5, 6] 
                        #                                  and not x.check_in and not x.check_out):
                        #     sheet.write(row, col, "A", a)
                        #     # sum_sakit += 1
                        # elif rec.attendance_ids.filtered(lambda x : x.isdate == dates_name and x.isdate <= date_to and dates_name.weekday() not in [5, 6] 
                        #                                  and not x.check_in and not x.check_out):
                        #     sheet.write(row, col, "A", a)
                            # sum_alpa += 1
                        
                        elif not rec.attendance_ids.filtered(lambda x : x.isdate == dates_name) and dates_name.weekday() in [5, 6] or pub_holiday.filtered(lambda x : x.date_from.date() == dates_name):
                            sheet.write(row, col, "", g)
                        elif not rec.attendance_ids.filtered(lambda x : x.isdate == dates_name and dates_name.weekday() not in [5, 6]):
                            sheet.write(row, col, "A", a)

                    else:
                        col = 0
                        holidays = self.env['hr.leave'].search([
                            ('employee_id', '=', rec.id), ('state', '=', 'validate'),
                            ('date_from', '<=', str(date_to)),
                            ('date_to', '>=', str(date_from))
                        ])
                        for holiday in holidays:
                            if type_id ==  holiday.holiday_status_id.id and holiday.keterangan_potongan == 'alpa':
                                sum_alpa += int(holiday.number_of_days)
                            elif type_id ==  holiday.holiday_status_id.id and holiday.keterangan_potongan == 'izin':
                                sum_izin += int(holiday.number_of_days)
                            if type_id != holiday.holiday_status_id.id and holiday.holiday_status_id.is_payment == 'no':
                                sum_sakit += int(holiday.number_of_days)
                        all_alpa += sum_alpa
                        all_sakit += sum_sakit
                        all_izin += sum_izin
                        sum_all = int(sum_alpa + sum_izin + sum_sakit)
                        all_total += sum_all
                        presentase = weekday_count * (weekday_count/100)
                        presentase = ((weekday_count - sum_all)/weekday_count)*100
                        sheet.write(row, col+tanggal+1, sum_alpa, text_center)
                        sheet.write(row, col+tanggal+2, sum_sakit, text_center)
                        sheet.write(row, col+tanggal+3, sum_izin, text_center)
                        sheet.write(row, col+tanggal+4, sum_all, text_center)
                        sheet.set_column(col+tanggal+5, col+tanggal+5, 10)
                        sheet.write(row, col+tanggal+5, str(round(presentase))+"%", text_center)
                        sheet.write(row+1, col+tanggal+1,all_alpa, text_center)
                        sheet.write(row+1, col+tanggal+2,all_sakit, text_center)
                        sheet.write(row+1, col+tanggal+3,all_izin, text_center)
                        sheet.write(row+1, col+tanggal+4,all_total, text_center)

                        sheet.write(row+1, col, "Hadir", p)
                        sheet.write(row+2, col, "Tidak Hadir", a)
                        sheet.write(row+3, col, "Lembur", o)
                        sheet.write(row+4, col, "Hari Libur", g)
                        sheet.write(row+5, col, "Dinas Luar Kota", d)
                        sum_alpa += 0
                        sum_sakit += 0
            weekday_count = 0
        else:
            dept = self.env['hr.department'].search([])
            sheet_employee = workbook.add_worksheet('Report Detail Employee')
            sheet_employee_summ = workbook.add_worksheet('Report Summary Employee')
            filter_dep = dept
            sheet_employee_summ.set_column(0, 0, 5)
            sheet_employee_summ.set_column(1, 1, 20)
            sheet_employee_summ.set_column(2, 2, 15)
            sheet_employee_summ.set_column(3, 3, 15)
            if departmant_id != 'all':
                filter_dep = dept.search([('id', '=', int(departmant_id))])
            row, col, laki,perempuan, tot_dep, no_dep = 4,0,0,0,0,0
            sheet_employee_summ.merge_range(row, col, row+1, col, 'No', header)
            sheet_employee_summ.merge_range(row, col+1, row+1, col+1, 'Name', header)
            sheet_employee_summ.merge_range(row, col+2, row, col+3, 'Gender', header)
            sheet_employee_summ.write(row+1, col+2, 'Laki-laki', header)
            sheet_employee_summ.write(row+1, col+3, 'Perempuan', header)
            sheet_employee_summ.merge_range(row, col+4, row+1, col+4, 'Total', header)
            row = 5
            for dep in filter_dep:
                no_dep += 1
                row += 1
                laki = len(filter_employee.filtered(lambda x: x.department_id.id == dep.id and  x.gender == 'male'))
                perempuan = len(filter_employee.filtered(lambda x: x.department_id.id == dep.id and  x.gender == 'female'))
                tot_dep = len(filter_employee.filtered(lambda x: x.department_id.id == dep.id))
                sheet_employee_summ.write(row, col, no_dep, text_center)
                sheet_employee_summ.write(row, col+1, dep.name, text_left)
                sheet_employee_summ.write(row, col+2, laki, text_center)
                sheet_employee_summ.write(row, col+3, perempuan, text_center)
                sheet_employee_summ.write(row, col+4, tot_dep, text_center)

            row = 4
            col = 0
            sheet_employee.set_column(0, 0, 5)
            sheet_employee.set_column(1, 1, 30)
            sheet_employee.set_column(2, 2, 15)
            sheet_employee.set_column(3, 3, 15)
            sheet_employee.set_column(4, 4, 25)
            sheet_employee.set_column(5, 5, 15)
            sheet_employee.set_column(6, 6, 15)
            sheet_employee.set_column(7, 7, 15)
            sheet_employee.set_column(8, 8, 15)
            sheet_employee.set_column(9, 9, 15)
            sheet_employee.write(row, col, 'No', header)
            sheet_employee.write(row, col+1, 'Name', header)
            sheet_employee.write(row, col+2, 'Date of Birth', header)
            sheet_employee.write(row, col+3, 'Entry Date', header)
            sheet_employee.write(row, col+4, 'NIK Staff(Employee Number)', header)
            sheet_employee.write(row, col+5, 'Department', header)
            sheet_employee.write(row, col+6, 'NIK', header)
            sheet_employee.write(row, col+7, 'NPWP', header)
            sheet_employee.write(row, col+8, 'Gender', header)
            sheet_employee.write(row, col+9, 'Address', header)
            no = 0
            for rec in filter_employee:
                row += 1
                no += 1
                sheet_employee.write(row, col, no, text_center)
                sheet_employee.write(row, col+1, rec.name, text_left)
                if rec.birthday:
                    sheet_employee.write(row, col+2, rec.birthday, date_style_border)
                else:
                    sheet_employee.write(row, col+2, "", text_left)
                if rec.start_date:
                    sheet_employee.write(row, col+3, rec.start_date, date_style_border)
                else:
                    sheet_employee.write(row, col+3, "", text_left)
                sheet_employee.write(row, col+4, rec.employee_number, text_center)
                sheet_employee.write(row, col+5, rec.department_id.name, text_center)
                sheet_employee.write(row, col+6, rec.identification_id, text_center)
                sheet_employee.write(row, col+7, rec.npwp, text_center)
                sheet_employee.write(row, col+8, rec.gender, text_center)
                if rec.user_id.partner_id.street:
                    sheet_employee.write(row, col+9, rec.user_id.partner_id.street, text_center)
                    sheet_employee.write(row, col+10, rec.user_id.partner_id.street2, text_center)
                    sheet_employee.write(row, col+11, rec.user_id.partner_id.city, text_center)
                    sheet_employee.write(row, col+12, rec.user_id.partner_id.state_id, text_center)
                    sheet_employee.write(row, col+13, rec.user_id.partner_id.country_id, text_center)
                else:
                    sheet_employee.write(row, col+9, "", text_center)