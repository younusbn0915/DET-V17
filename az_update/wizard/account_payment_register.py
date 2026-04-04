# -*- coding: utf-8 -*-
from collections import defaultdict
import json

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools import frozendict


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    is_intercompany = fields.Boolean(string="Intercompany")
    
    payment_intercompany = fields.One2many('payment.intercompany.wizard', 'register_payment_id')

    def _init_payments(self, to_process, edit_mode=False):
        payments = super()._init_payments(to_process, edit_mode=edit_mode)
        for payment in payments:
            payment.is_intercompany = self.is_intercompany
            
            for rec in self.payment_intercompany:
                vals = {
                    'account_id': rec.account_id.id,
                    'percentage': rec.percentage,
                    'amount': rec.amount,
                    'company_id': rec.company_id.id,
                    'payment_id': payment.id,
                }
                if rec.analytic_distribution:
                    vals['analytic_distribution'] = rec.analytic_distribution
                interpayment = self.env['payment.intercompany'].create(vals)
                
        return payments

    def action_create_payments(self):
        if self.payment_intercompany:
            total_percentage = sum(self.payment_intercompany.mapped('percentage'))
            total_amount = sum(self.payment_intercompany.mapped('amount'))
            if total_percentage > 100 or  total_percentage < 0:
                raise ValidationError(_('Intercompany payment percentage should be 1% to 100%.'))
            if total_amount > self.amount:
                raise ValidationError(_('Intercompany payment amount should not greater than actual amount.'))
        return super().action_create_payments()


    @api.model
    def default_get(self, fields_list):
        # OVERRIDE
        res = super().default_get(fields_list)

        # if 'line_ids' in fields_list and 'line_ids' not in res:

        #     # Retrieve moves to pay from the context.

        #     if self._context.get('active_model') == 'account.move':
        #         lines = self.env['account.move'].browse(self._context.get('active_ids', [])).line_ids
        #     elif self._context.get('active_model') == 'account.move.line':
        #         lines = self.env['account.move.line'].browse(self._context.get('active_ids', []))
        #     else:
        #         raise UserError(_(
        #             "The register payment wizard should only be called on account.move or account.move.line records."
        #         ))

        #     if 'journal_id' in res and not self.env['account.journal'].browse(res['journal_id']).filtered_domain([
        #         *self.env['account.journal']._check_company_domain(lines.company_id),
        #         ('type', 'in', ('bank', 'cash')),
        #     ]):
        #         # default can be inherited from the list view, should be computed instead
        #         del res['journal_id']

        #     # Keep lines having a residual amount to pay.
        #     available_lines = self.env['account.move.line']
        #     valid_account_types = self.env['account.payment']._get_valid_payment_account_types()
        #     for line in lines:
        #         if line.move_id.state != 'posted':
        #             raise UserError(_("You can only register payment for posted journal entries."))

        #         if line.account_type not in valid_account_types:
        #             continue
        #         if line.currency_id:
        #             if line.currency_id.is_zero(line.amount_residual_currency):
        #                 continue
        #         else:
        #             if line.company_currency_id.is_zero(line.amount_residual):
        #                 continue
        #         available_lines |= line

        #     # Check.
        #     if not available_lines:
        #         raise UserError(_("You can't register a payment because there is nothing left to pay on the selected journal items."))
        #     if len(lines.company_id.root_id) > 1:
        #         raise UserError(_("You can't create payments for entries belonging to different companies."))
        #     if len(set(available_lines.mapped('account_type'))) > 1:
        #         raise UserError(_("You can't register payments for journal items being either all inbound, either all outbound."))

        #     res['line_ids'] = [(6, 0, available_lines.ids)]

        if self._context.get('hr_payroll_payment_register'):
            pass
        return res

class PayInterCompanyWizard(models.TransientModel):
    _name = 'payment.intercompany.wizard'
    _inherit = ['analytic.mixin']

    account_id = fields.Many2one('account.account')
    percentage = fields.Float(string="Percentage")
    amount = fields.Float(string="Amount")
    company_id = fields.Many2one('res.company')
    register_payment_id = fields.Many2one('account.payment.register')
    
    @api.onchange('percentage','register_payment_id.amount')
    # @api.depends('percentage','register_payment_id.amount')
    def onchange_percentage(self):
        for rec in self:
            rec.amount = self.register_payment_id.amount * (rec.percentage / 100) 
            
    # @api.onchange('amount','register_payment_id.amount')
    # def onchange_amount(self):
    #     for rec in self:
    #         rec.percentage = 33



    # Company dependent JSON fields are not yet supported
    # analytic_distribution_text = fields.Text()
    analytic_distribution = fields.Json(inverse="_inverse_analytic_distribution", store=False, precompute=False)
    analytic_account_ids = fields.Many2many('account.analytic.account', compute="_compute_analytic_account_ids", copy=True)

    # @api.depends_context('company')
    # @api.depends('analytic_distribution_text')
    # def _compute_analytic_distribution(self):
    #     for record in self:
    #         record.analytic_distribution = json.loads(record.analytic_distribution_text or '{}')

    # def _inverse_analytic_distribution(self):
    #     for record in self:
    #         record.analytic_distribution_text = json.dumps(record.analytic_distribution)

    @api.depends('analytic_distribution')
    def _compute_analytic_account_ids(self):
        for record in self:
            record.analytic_account_ids = bool(record.analytic_distribution) and self.env['account.analytic.account'].browse(
                list({int(account_id) for ids in record.analytic_distribution for account_id in ids.split(",")})
            ).exists()



    @api.constrains('analytic_distribution')
    def _check_analytic(self):
        for record in self:
            record.with_context({'validate_analytic': True})._validate_distribution(**{
                'company_id': record.company_id.id,
            })
