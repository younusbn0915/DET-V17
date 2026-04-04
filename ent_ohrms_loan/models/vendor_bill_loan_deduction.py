from odoo import api, fields, models
from odoo.exceptions import UserError

class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_check_bill_loan_deduction(self):
        self.ensure_one()
        # Find the latest approved and unpaid loan for this vendor (partner)
        # Find the latest unpaid loan line for this loan
        loan_line = self.env['hr.loan.line'].search([
            ('vendor_id', '=', self.partner_id.id),
            ('paid', '=', False),
            ('loan_id.state', '=', 'approve'), 
        ], order='date asc', limit=1)
        if not loan_line:
            raise UserError("No unpaid loan installment found for this vendor.")
        # loan = self.env['hr.loan'].search([
        #     ('vendor_id', '=', self.partner_id.id),
        #     ('state', '=', 'approve'),
        # ], order='date asc', limit=1)
        # if not loan:
        #     raise UserError("No approved loan found for this vendor.")
        # if loan_line.loan_id.state != 'approve':
        #     raise UserError("The loan is not approved yet.")
        if loan_line.loan_id.deduction_type == 'percentage':
            # Open wizard
            return {
                'type': 'ir.actions.act_window',
                'name': 'Loan Deduction by Percentage',
                'res_model': 'account.bill.loan.percentage.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'default_move_id': self.id,
                    'default_vendor_id': self.partner_id.id,
                    'default_original_bill_total': self.amount_total,
                    'default_original_loan_total': loan_line.amount- loan_line.paid_amount,
                    # 'default_percentage': loan.percentage,
                    'default_currency_id': self.currency_id.id,
                    'default_loan_id': loan_line.loan_id,

                }
            }


        # Find the product named "Loan Service"
        product = self.env['product.product'].search([('name', '=', 'Loan Service')], limit=1)
        if not product:
            raise UserError("Product 'Loan Service' not found.")

        # Check if a line with this product already exists to avoid duplicates
        existing_line = self.line_ids.filtered(lambda l: l.product_id == product)
        if existing_line:
            raise UserError("A Loan Service line already exists on this bill.")

        # Add the loan deduction line
        new_line_vals= {
            'product_id': product.id,
            'price_unit': -loan_line.amount,
            'tax_ids': [(6, 0, [])]  # No taxes

            # Optionally set other fields as needed
            # 'name': product.name,
            # 'quantity': 1,
            # 'account_id': product.property_account_expense_id.id,
            # 'partner_id': self.partner_id.id,
        }
        self.write({'line_ids': [(0, 0, new_line_vals)]})

        return True
    
    # @api.onchange('state')
    def action_update_loan_installment_paid(self, paid=True):
        self.ensure_one()
        product = self.env['product.product'].search([('name', '=', 'Loan Service')], limit=1)
        if not product:
            return True  # No product, nothing to do

        loan_service_prod = self.line_ids.filtered(lambda l: l.product_id == product)
        if not loan_service_prod:
            return True

        # Find the latest approved loan for this vendor
        loan_line = self.env['hr.loan.line'].search([
            ('vendor_id', '=', self.partner_id.id),
            ('paid', '=', False),
            ('loan_id.state', '=', 'approve'), 
        ], order='date asc', limit=1)
        if not loan_line:
            return True

        if loan_line.loan_id.deduction_type == 'percentage':
            # For percentage, adjust loan_amount directly
            deduction = abs(loan_service_prod.price_unit)
            if paid:
                loan_line.paid_amount += deduction
                if loan_line.amount == loan_line.paid_amount:
                    loan_line.paid = paid
            else:
                loan_line.paid_amount -= deduction
        else:
            if loan_line:
                loan_line.paid = paid
                loan_line.paid_amount = abs(loan_service_prod.price_unit)
        return True

    def action_post(self):
        # Call the original method by name using the model's _action_post method
        # This is an alternative to using super(), but it still calls the default logic.
        # raise UserError(str(self.read()))
        res = super().action_post()
        # raise UserError(str(self.read()))
        for move in self:
            move.action_update_loan_installment_paid(paid=True)
        return res

    def button_draft(self):
        res = super().button_draft()
        for move in self:
            move.action_update_loan_installment_paid(paid=False)
        return res
    
