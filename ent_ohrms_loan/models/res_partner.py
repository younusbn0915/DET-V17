from odoo import models, fields

class ResPartner(models.Model):
    """Add new tab to display partner's loan count"""
    _inherit = "res.partner"
    is_billing = fields.Boolean(string="Is Billing", help="Indicates if this partner is for billing purposes")
