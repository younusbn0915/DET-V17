{
    'name': "bn_approval_for_purchase_order",
    'summary': """ """,
    'description': """
    Long description of module's purpose
    """,
    'author': "Arsalan Ahmed",
    'sequence':-1000,
    'website': "http://www.bytesnode.com",
    "category": "sale",
    'version': '0.1',
    'depends': ['base','purchase' ,'account'],
    'data': [
        'security/group.xml',
        'views/purchase_order.xml',
        'views/search_view_purhcase_order.xml',
        'views/vendor_bill.xml',
    ],
    'application':False,
    'installable': True,
    'auto_install': False,
    'assets': {
        'web.assets_backend': [
            'bn_purchase_order_approval/static/src/js/payment_alert.js',
        ],
    }
}