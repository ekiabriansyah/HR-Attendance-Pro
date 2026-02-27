from odoo import fields, models


class UpdateAttendanceWizard(models.TransientModel):
    _name = 'update.attendance.wizard'
    _description = 'Update Attendance Wizards'

    start_date = fields.Date('Start Date', required=True, default=fields.Date.today())
    end_date = fields.Date('End Date', required=True, default=fields.Date.today())
    user_id = fields.Many2one('res.users', default=lambda self: self.env.user)

    def log_attendance(self):
        """Update logs first before updating the attendance data."""
        self.env['device.list'].get_device_log(self.start_date, True)
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    def sync_attendance(self):
        """Update the attendance data directly using existing logs."""
        self.env['hr.attendance'].sync_attendance(self.start_date)
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    def check_overtime(self):
        """Create overtime using attendance data."""
        self.env['hr.attendance'].create_overtime(self.start_date, self.end_date)
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    def check_penalty(self):
        """Create penalty using attendance data."""
        self.env['hr.attendance'].create_penalty(self.start_date, self.end_date)
        return {'type': 'ir.actions.client', 'tag': 'reload'}
