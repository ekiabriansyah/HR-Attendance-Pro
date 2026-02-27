# -*- coding: utf-8 -*-

{
    'name': 'Custom Report HR',
    'author': 'Raka ADitya',
    'company': 'mirae Raka',
    'maintainer': 'mirae Raka',
    'website': 'https://raka.in',
    'summary': '''Module Custom Report HR''',
    'description': 'Custom Report HR.',
    'depends': ['hr', 'mirae_base', 'mirae_attendance', 'report_xlsx', 'hr_holidays'],
    'category': 'Human Resources',
    'data': [
        'security/ir.model.access.csv',
        'reports/main_reports.xml',
        'reports/template_report_attendance.xml',
        'reports/template_report_employee.xml',
        'reports/template_permohonan_cuti.xml',
        'reports/template_surat_tugas.xml',
        'reports/template_jatah_cuti.xml',
        'wizards/wz_report_attendance.xml',
        'wizards/wz_report_jatah_cuti.xml',
        # 'views/paperformat.xml'
    ],
    'version': '16.0.0.0',
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
    'auto_install': False,
}
