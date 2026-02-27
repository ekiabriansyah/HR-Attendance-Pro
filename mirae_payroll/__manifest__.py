# -*- coding: utf-8 -*-
{
    'name': 'Payroll Mirae',
    'version': '1.0.0',
    'summary': 'Payroll For Mirae',
    'sequence': -10,
    'description': """Payroll For Mirae Asia Pasifik""",
    'category': 'hr',
    'author': 'Mirae',
    'maintainer': 'Mirae',
    'website': '',
    'license': 'AGPL-3',
    'depends': ['mirae_attendance', 'mirae_employee', 'report_xlsx'],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'data/sequence.xml',
        'views/mirae_payroll.xml',
        'views/mirae_pay_temporary.xml',
        'views/mirae_pay_craft.xml',
        'views/mirea_pay_rewards.xml',
        'views/mirae_payroll_run.xml',
        'views/mirae_rewards_run.xml',
        'views/mirae_attendance.xml',
        'report/main_report.xml',
        'report/report_payroll.xml',
        'report/report_rewards.xml',
        'wizards/wz_pay_temporary.xml',
        'wizards/wz_posted_payroll.xml',
        'wizards/wz_report_payroll.xml',
        'wizards/wz_rewards.xml',
        'wizards/wz_rewards_post.xml',
        'wizards/extra_payroll_wizard_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'assets': {
        'web.assets_backend': [
            'mirae_payroll/static/src/js/*.js',
            'mirae_payroll/static/src/xml/*.xml'
        ]
    }

}
