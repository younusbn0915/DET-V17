from odoo import models, fields, api, _ 



class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'
    total_items = fields.Float(string="Total Items", compute="_compute_qty")
    total_qty = fields.Float(string="Total Qty", compute="_compute_qty")

    @api.onchange('order_line')
    def _compute_qty(self):
        for rec in self:
            rec.total_items = len(rec.order_line.filtered(lambda l: not l.display_type))
            rec.total_qty = sum(rec.order_line.filtered(lambda l: not l.display_type).mapped('product_qty'))
