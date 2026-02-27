# -*- coding: utf-8 -*-
{
    'name': 'Employee Mirae',
    'version': '1.0.0',
    'summary': 'Employee For Mirae',
    'sequence': -10,
    'description': """Employee For Mirae Asia Pasifik""",
    'category': 'hr',
    'author': 'Mirae',
    'maintainer': 'Mirae',
    'website': '',
    'license': 'AGPL-3',
    'depends': [ 'base', 'hr',],
    'data': [        
        'views/mirae_employee_view.xml',
    ],    
    'installable': True,
    'application': False,
    'auto_install': False,

    # 'assets': {
    #     'web.assets_backend': [
    #         'mirae_employee/static/src/js/*.js',
    #         'mirae_employee/static/src/xml/*.xml'
    #     ]
    # }
}