from odoo import fields, models, api, _

class MiraeEmployee(models.Model):
    _inherit = "hr.employee"
    
    employee_number = fields.Char(name="Employee Number", required=True)
    staff = fields.Boolean(string="Staff", default=True)
    religion = fields.Char("Religion")
    npwp = fields.Char("NPWP")
    start_date = fields.Date("Tanggal Masuk")
    end_date = fields.Date("Tanggal Keluar")
    dif_staff= fields.Boolean(default=False)
    uang_makan = fields.Float("Uang Makan")
    uang_transport = fields.Float("Uang Transpot")
    rewards = fields.Float("Rewards")

    _sql_constraints = [
        ('uniq_employee_number', 'unique(employee_number)', 
         "A Employee Number already exists with this name . Employee Number must be unique!"),
    ]

    @api.onchange("dif_staff")
    def _onchange(self):
        if not self.dif_staff:
            self.uang_makan = 0
            self.uang_transport = 0
            self.rewards = 0

    def print_rekap_employee(self, test):
        # emp = self.env.context.get('active_ids', [])
        employees = self.env['hr.employee'].search([])
        datas = {
            'ids': [],
            'model': 'hr.employee',
            # 'form': self.env['hr.employee'].search([]),
            # 'form': test
        }
        # print("SUDAH TERPANGIlllllllll", datas, employees)
        return self.env.ref('mirae_employee.employee_rekap2_report_action').report_action(employees, data=datas)
    
    # def register_absent(self):



class MiraeEmployeePublic(models.Model):
    _inherit = "hr.employee.public"

    employee_number = fields.Char(readonly=True)
    staff = fields.Boolean(readonly=True)
    dif_staff= fields.Boolean(invisible=True)
    religion = fields.Char("Religion")
    npwp = fields.Char("NPWP")
    start_date = fields.Date("Tanggal Masuk")
    end_date = fields.Date("Tanggal Keluar")
    uang_makan = fields.Float("Uang Makan")
    uang_transport = fields.Float("Uang Transpot")
    rewards = fields.Float("Rewards")