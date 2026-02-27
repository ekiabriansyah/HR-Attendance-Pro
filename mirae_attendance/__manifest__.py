# -*- coding: utf-8 -*-
{
    'name': 'Attendance Mirae',
    'version': '1.0.0',
    'summary': 'Attendance For Mirae',
    'sequence': -10,
    'description': """Attendance For Mirae Asia Pasifik""",
    'category': 'hr',
    'author': 'Mirae',
    'maintainer': 'Mirae',
    'website': '',
    'license': 'AGPL-3',
    'depends': ['hr_attendance', 'hr_holidays'],
    'data': [
        'security/device_security.xml',
        'security/ir.model.access.csv',
        'data/get_log.xml',
        'views/device_view.xml',
        'views/mirae_attendance_view.xml',
        'views/mirae_resource_calendar_view.xml',
        'views/mirae_res_config.xml',
        'views/mirae_cuti_bersama.xml',
        'wizards/view_create_attendance_wz.xml',
        'wizards/update_attendance_wizard_views.xml',
    ],
    'external_dependencies': {
        'python': ['pymssql', 'pyzk'],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'assets': {
        'web.assets_backend': [
            'mirae_attendance/static/src/js/*.js',
            'mirae_attendance/static/src/xml/*.xml',
            'mirae_attendance/static/src/scss/stick.scss'
        ]
    }
}
