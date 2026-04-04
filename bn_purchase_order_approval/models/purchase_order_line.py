from odoo import models, fields, api


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'


    tax_amount = fields.Monetary(
        string='Tax Amount',
        compute='_compute_tax_amount',
        currency_field='currency_id',
        store=True
    )

    @api.depends('price_subtotal', 'taxes_id', 'product_qty', 'price_unit')
    def _compute_tax_amount(self):
        for line in self:
            taxes = line.taxes_id.compute_all(
                line.price_unit,
                line.order_id.currency_id,
                line.product_qty,
                product=line.product_id,
                partner=line.order_id.partner_id
            )
            line.tax_amount = taxes['total_included'] - taxes['total_excluded']