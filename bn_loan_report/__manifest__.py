{
    'name': 'Loan Report',
    'version': '1.0',
    'author': 'Syed Owais Noor',
    'website': 'https://bytesnode.com/',
    'license': 'LGPL-3',
    'category': 'BytesNode/Loan Report',
    'depends': [
        'ent_ohrms_loan'
    ],
    'data': [
        'security/ir.model.access.csv',
        'wizards/loan_report_action.xml',
        'wizards/loan_ledger_action.xml',
        'reports/loan_report_data.xml',
        'reports/loan_ledger_report.xml',
    ],
    'auto_install': False,
    'application': False,
}