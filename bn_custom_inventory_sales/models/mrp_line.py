from odoo import models, fields, api

class StockMove(models.Model):
    _inherit = 'stock.move'

    on_hand_quantity = fields.Float(
        string='On Hand Quantity',
        compute='_compute_on_hand_quantity',
        store=False,
        help='On-hand quantity in the MO Components Location (WH/Stock)'
    )
    @api.depends('product_id', 'raw_material_production_id.location_src_id')
    def _compute_on_hand_quantity(self):
        for move in self:
            mo = move.raw_material_production_id
            if mo and mo.location_src_id and move.product_id:
                # Fetch stock.quant records for the product and location
                quants_data = self.env['stock.quant'].read_group(
                    [('product_id', '=', move.product_id.id), ('location_id', '=', mo.location_src_id.id)],
                    ['quantity:sum'],
                    []
                )
                move.on_hand_quantity = quants_data[0]['quantity'] if quants_data else 0.0
            else:
                move.on_hand_quantity = 0.0