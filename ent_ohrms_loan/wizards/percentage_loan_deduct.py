from odoo import models, fields, api, _
from odoo.exceptions import UserError

class AccountBillLoanPercentageWizard(models.TransientModel):
    _name = 'account.bill.loan.percentage.wizard'
    _description = 'Loan Deduction by Percentage Wizard'

    move_id = fields.Many2one('account.move', string='Bill', readonly=True)
    vendor_id = fields.Many2one('res.partner', string='Vendor', readonly=True)
    original_bill_total = fields.Monetary(string='Bill Total', readonly=True)
    # paid_amount = fields.Monetary(string='Paid Amount', readonly=True)
    original_loan_total = fields.Monetary(string='Loan Total', readonly=True)
    bill_total = fields.Monetary(string='Bill Total After Deduction', readonly=True, compute='_compute_deduction')
    loan_total = fields.Monetary(string='Loan Total After Deduction', readonly=True, compute='_compute_deduction')
    percentage = fields.Float(string='Deduction Percentage', readonly=False)
    deduction_amount = fields.Monetary(string='Deduction Amount', readonly=True, compute='_compute_deduction')
    currency_id = fields.Many2one('res.currency', string='Currency', readonly=True)

    @api.depends('percentage', 'original_bill_total', 'original_loan_total')
    def _compute_deduction(self):
        for wizard in self:
            bill_total = wizard.original_bill_total or 0.0
            loan_total = wizard.original_loan_total or 0.0
            percentage = wizard.percentage or 0.0
            deduction = (bill_total * percentage) / 100.0
            if deduction > loan_total:
                wizard.deduction_amount = loan_total
                wizard.bill_total = bill_total - loan_total
                wizard.loan_total = 0.0
                wizard.show_warning = True
            else:
                wizard.deduction_amount = deduction
                wizard.bill_total = bill_total - deduction
                wizard.loan_total = loan_total - deduction
                wizard.show_warning = False

    show_warning = fields.Boolean(string="Show Warning", compute='_compute_deduction')

    @api.onchange('percentage')
    def _onchange_percentage(self):
        if self.show_warning:
            return {
                'warning': {
                    'title': _('Warning'),
                    'message': _('Deduction amount cannot exceed the remaining loan amount!'),
                }
            }

    def action_deduct(self):
        self.ensure_one()
        if self.deduction_amount <= 0:
            raise UserError(_("Deduction amount must be greater than zero."))
        # Find the product named "Loan Service"
        product = self.env['product.product'].search([('name', '=', 'Loan Service')], limit=1)
        if not product:
            raise UserError(_("Product 'Loan Service' not found."))

        # Add the deduction line to the bill
        self.move_id.write({
            'line_ids': [(0, 0, {
                'product_id': product.id,
                'price_unit': -self.deduction_amount,
                'quantity': 1,
                'name': product.name,
                'account_id': product.property_account_expense_id.id or product.categ_id.property_account_expense_categ_id.id,
                'partner_id': self.vendor_id.id,
                'currency_id': self.currency_id.id,
                'tax_ids': [(6, 0, [])],
            })]
        })
        return {'type': 'ir.actions.act_window_close'}