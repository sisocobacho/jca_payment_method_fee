{
    'name': 'JCA Payment Method Fee',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Payment Providers',
    'summary': 'Apply checkout fees based on selected payment method.',
    'description': 'Adds payment method fee rules for website checkout and applies the fee as a '
                   'sale order line based on the tax-included order total.',
    'depends': ['sale', 'website_sale', 'payment', 'account_payment'],
    'author': 'JCA',
    'data': [
        'security/ir.model.access.csv',
        'data/payment_method_fee_data.xml',
        'views/payment_method_fee_rule_views.xml',
        'views/payment_method_views.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'jca_payment_method_fee/static/src/interactions/payment_fee_checkout.js',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
