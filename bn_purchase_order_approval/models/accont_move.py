from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError


from datetime import timedelta, date


class AccountMove(models.Model):
    _inherit = 'account.move'

    show_payment_alert = fields.Boolean(
        string='Show Payment Alert',
        compute='_compute_show_payment_alert',
        store=True  # Make True if you want it stored in the database
    )

    @api.depends('invoice_date', 'invoice_date_due', 'payment_state', 'move_type')
    def _compute_show_payment_alert(self):
        
        today = date.today()
        
        for move in self:
            move.show_payment_alert = False  # default
            if (
                move.move_type == 'in_invoice' and
                move.invoice_date and
                move.invoice_date_due and
                move.payment_state == 'not_paid'
            ):
               days_difference = (move.invoice_date_due - move.invoice_date).days
              

               if days_difference > 0:
                    
                    half_due_date = move.invoice_date + timedelta(days=days_difference // 2)
                    
                    # Use <= to allow flexibility for daily cron jobs or small delays
                    # raise UserError(str(half_due_date))
                    # Check if today is greater than or equal to half the due date  
                    # raise UserError(str(move.show_payment_alert))
                    if today >= half_due_date or  today >= move.invoice_date_due:
                        
                        move.show_payment_alert = True
                        # raise UserError(str(move.show_payment_alert))
