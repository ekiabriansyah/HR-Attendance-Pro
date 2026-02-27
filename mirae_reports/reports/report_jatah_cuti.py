from odoo import api, fields, models, _
from odoo.exceptions import UserError

class JatahCUtiReport(models.AbstractModel):
    _name = 'report.mirae_reports.jatah_cuti_report'
    _description = 'Report Jatah Cuti'

  
    @api.model
    def _get_jatah_cuti(self, empid, year, status_jatah):
        employee = self.env['hr.employee'].browse(empid)
        leave = self.env['hr.leave'].search([('employee_id', '=', empid), ('state', 'in', ['confirm', 'validate'])])
        leave_allocation = self.env['hr.leave.allocation'].search([('employee_id', '=', empid), ('state', '=', 'validate')])
        type_leave = self.env['ir.config_parameter'].sudo().get_param('mirae_attendance.type_leave')
        type_id = int(type_leave)

        text_sisa, status = "", "pass"
        jatah, jatah_h, jatah_d, jatah_ah, total_peng_hours, pengguna_hours, sisa_days, penggunaan, \
        sisa_jam, con, peng, var_tot, var_a, var_p, var_ah, var_ph, t_round = 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
        sisa_days, con_lembur_weekday, sisa_days_lembur_weekend, sisa_jam_lembur_weekend = 0,0,0,0
        cba, ubah_sisa = 0,0
        var=0
        
        for rec in leave_allocation.filtered(lambda x : x.holiday_status_id.id == type_id 
                                             and int(x.date_to.strftime('%Y'))==year):
            if rec.number_of_days and rec.type_create == 'm':
                peng = rec.number_of_days / 8
            elif rec.number_of_days == 9:
                peng = 9

            if peng == 9 or rec.number_of_days == 1:
                con = rec.number_of_days
            else:
                con = rec.number_of_days / 0.125

            if con == 1:
                con_lembur_weekday += con
            else:
                if con == 9:
                    jatah += con   
                    jatah_ah += con                 
                else:
                    jatah_h += con
            
            jatah = jatah+jatah_h
            jatah_d = jatah_h/9
            
            sisa_days_lembur_weekend = int(con_lembur_weekday/8)
            sisa_jam_lembur_weekend = int(round((con_lembur_weekday/8), 2))

            # print("########## ", employee.name, '##', peng, '##', con, '##', con_lembur_weekday, '#', 
            #       sisa_days_lembur_weekend, '#', sisa_jam_lembur_weekend, '#', rec.number_of_days)
            
            if sisa_jam_lembur_weekend > 0:
                sisa_jam_lembur_weekend = 1
            else:
                sisa_jam_lembur_weekend = 0
            sisa_days_lembur_weekend = sisa_days_lembur_weekend + sisa_jam_lembur_weekend
            
            # print("=============",sisa_days_lembur_weekend, "===", sisa_days_lembur_weekend, sisa_jam_lembur_weekend)

            # print("########## ", employee.name, '#', sisa_days_lembur_weekend, sisa_jam_lembur_weekend)
            
            penggunaan = sum(leave.filtered(lambda x : x.holiday_status_id.id == type_id and x.request_unit_hours == False
                                                  and int(x.request_date_from.strftime('%Y'))==year).mapped('number_of_days'))
            pengguna_hours = sum(leave.filtered(lambda x : x.holiday_status_id.id == type_id and x.request_unit_hours == True
                                                  and int(x.request_date_from.strftime('%Y'))==year).mapped('number_of_days'))/0.125
            # total_peng_hours = (penggunaan/0.125) + penggunaan + pengguna_hours
            total_peng_hours = (penggunaan/0.125) + penggunaan 
            # sisa_jam = jatah - total_peng_hours
            sisa_jam = jatah - total_peng_hours
            


            if sisa_jam < 0:
                status = "kurang"
            elif sisa_jam > 0:
                status = "lebih"
            if sisa_jam >= 9 or sisa_jam <= -9 or sisa_jam != 1 or sisa_jam != -1:
                sisa_days = int(sisa_jam/9)
                if status == 'kurang':
                    ubah_sisa = sisa_jam * -1
                    cba = int(ubah_sisa%9)
                else:
                    cba = int((sisa_jam+sisa_jam_lembur_weekend)%9)
                    sisa_days = sisa_days
                text_sisa = str(sisa_days+sisa_days_lembur_weekend)#+" Days"+"  "+str(cba)+" Hours"
            else:
                cba = int(sisa_jam)
                text_sisa = str(sisa_days)+" Days"+"  "+str(cba)+" Hours"
        
        # print("########## ", employee.name, '#', penggunaan, '#', pengguna_hours, '#', 
        #         total_peng_hours, '#', jatah, '#', jatah_h, '#', jatah_d, '#', sisa_days, '#', 
        #         sisa_jam, '#', con_lembur_weekday, jatah_ah)
        
        jatah_nothing = leave_allocation.filtered(lambda x : x.holiday_status_id.id == type_id and int(x.date_to.strftime('%Y'))==year)
        if not jatah_nothing:
            penggunaan = sum(leave.filtered(lambda x : x.holiday_status_id.id == type_id and x.request_unit_hours == False
                                                  and int(x.request_date_from.strftime('%Y'))==year).mapped('number_of_days'))
            pengguna_hours = sum(leave.filtered(lambda x : x.holiday_status_id.id == type_id and x.request_unit_hours == True
                                                  and int(x.request_date_from.strftime('%Y'))==year).mapped('number_of_days'))/0.125
            
            sisa_jam = (penggunaan/0.125) + penggunaan + pengguna_hours
            if sisa_jam >= 9:
                sisa_days = int(sisa_jam/9)
                cba = int(ubah_sisa%9)
                text_sisa = str(-sisa_days)+" Days"+"  "+str(cba)+" Hours"
        
        var_a = int(con_lembur_weekday/8)
        var_p = int(pengguna_hours/8)
        var_ah = int(con_lembur_weekday%8)
        var_ph = int(pengguna_hours%8)
        var_tot = int(jatah_d+((jatah_ah-total_peng_hours)/9)+var_a-var_p)        

        if (var_ah-var_ph) < 0 and var_tot > 0 :
            var_tot = int(jatah_d+((jatah_ah-total_peng_hours)/9)+var_a-var_p)-1
            t_round = 8+(var_ah-var_ph)
        elif (var_ah-var_ph) > 0 and var_tot < 0:
            var_tot = int(jatah_d+((jatah_ah-total_peng_hours)/9)+var_a-var_p)+1
            if (8-(var_ah-var_ph))==0:
                t_round = 0
            else:
                t_round = '-'+str(8-(var_ah-var_ph))
        else:
            t_round =(var_ah-var_ph)

        
        if pengguna_hours == 0:
            var = 0
        else:
            var = '-'+str(int(pengguna_hours))


        return{
            'emp': employee.name,
            'penggunaan': penggunaan, 
            'sisa_jam': jatah_ah-total_peng_hours, #sisa_jam,
            'sisa_days': int((jatah_ah-total_peng_hours)/9),#sisa_days,
            'status_jatah': status_jatah,
            'con_lembur_weekday': con_lembur_weekday,
            'sisa_days_lembur_weekend': sisa_days_lembur_weekend,
            'text_sisa' : var_tot, #text_sisa,
            'jatah_h': int(jatah_h),
            'jatah_d': int(jatah_d),
            'pengguna_hours':  var, #'-'+str(int(pengguna_hours)),
            # 'tot_round': int((jatah_d+((jatah_ah-total_peng_hours)/9)+round(con_lembur_weekday/8)-round(pengguna_hours/8)))
            'tot_round': t_round, #var_ah-var_ph,
        }
    
    def _get_data_from_report(self, employee_ids, year, status_jatah):
        res = []
        Employee = self.env['hr.employee']
        if employee_ids:                       
            res.append({'data': [
                    self._get_jatah_cuti(emp.id, year, status_jatah)
                    for emp in Employee.browse(employee_ids)
                ]})
        return res

    @api.model
    def _get_report_values(self, docids, data=None):
        return{
            'leave': self._get_data_from_report(data['form']['employee_ids'], 
                                                data['form']['year'], data['form']['status_jatah']),
        }