# -*- coding: utf-8 -*-
{
    'name': 'Mirae - Lunch',
    'version': '16.0.0.1.0',
    'category': 'hr',
    'summary': 'Lunch for Mirae',
    'author': 'Mirae, Odoo Community Association (OCA)',
    'maintainer': 'Mirae',
    'depends': ['hr', 'lunch'],
    'data': [
        'security/mirae_lunch_security.xml',
        'security/ir.model.access.csv',
        'data/mirae_lunch_data.xml',
        'views/mirae_lunch_views.xml',
        'views/hr_employee_views.xml',
        'views/res_config_settings.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'external_dependencies': {
        'python': ['pyzk'],
    },
    'assets': {
        'web.assets_backend': [
            'mirae_lunch/static/src/scss/lunch_portal.scss',
            'mirae_lunch/static/src/js/lunch_portal.js',
            'mirae_lunch/static/src/xml/lunch_portal.xml',
        ],
    },
    'uninstall_hook': 'uninstall_hook',
    'license': 'AGPL-3',
}
