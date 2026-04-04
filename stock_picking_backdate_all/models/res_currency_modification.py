from odoo import fields, models, api, _


class Res_Currency_Modification(models.Model):
    _inherit = 'res.currency'
    
    decimal_places = fields.Integer(readonly=False)