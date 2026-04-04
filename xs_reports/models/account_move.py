from odoo import models, fields, api, _  


class AccountMove(models.Model):
    _inherit = 'account.move'

    partner_email = fields.Char(string="Email", related="partner_id.email")
    partner_phone = fields.Char(string="Contact", related="partner_id.phone")