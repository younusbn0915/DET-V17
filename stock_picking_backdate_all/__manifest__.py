{
    'name': 'Stock Picking Backdate',
    'version': '18.0',
    'category': 'Extra Tools',
    'author': "Osama Shaikh | codzCrafters",
    'website': "",
    'summary': 'This module allows you to entry the stock accounting details in backdate.',
    'depends': [
        'stock','account'
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'wizard/change_to_backdate_wiz.xml',
        'views/stock_picking_backdate_action.xml'
    ],
    
    'application': False,
    'installable': True,
    'auto_install': False,
}
