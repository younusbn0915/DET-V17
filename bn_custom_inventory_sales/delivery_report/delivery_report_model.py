from odoo import models, fields, api
from odoo.exceptions import UserError
import json


class StockMove(models.Model):
    _inherit = 'stock.move'
    
    packaging_info = fields.Text(
        string="Packaging Data",
        compute="_compute_packaging_info",
        help="JSON-encoded packaging data for reports",
        store=False
    )
    product_image = fields.Binary(
        related='product_id.image_128',
        string="Product Image",
        readonly=True
    )

    brand_id = fields.Many2one(
        'product.brand',
        string='Brand Name',
        compute='_compute_brand_id',
        store=True
    )
    
    @api.depends('sale_line_id.brand_id')
    def _compute_brand_id(self):
        """Get brand from linked sale order line"""
        for move in self:
            if move.sale_line_id and move.sale_line_id.brand_id:
                move.brand_id = move.sale_line_id.brand_id
            else:
                move.brand_id = False
    
    @api.depends('product_id.packaging_ratio_id')
    def _compute_packaging_info(self):
        for move in self:
            packaging_data = []
            ratio = move.sale_line_id.packaging_ratio_id
            
            if ratio and ratio.size_start and ratio.size_end:
                # Generate sizes based on ratio's size range
                active_sizes = [
                    f'size_{s}' 
                    for s in range(6, 12)
                ]
                color_attribute = move.product_id.product_template_attribute_value_ids.filtered(
                    lambda v: v.attribute_id.name == 'Color'
                )
                size_attribute = move.product_id.product_template_attribute_value_ids.filtered(
                    lambda v: v.attribute_id.name == 'Size'
                )
                color = color_attribute.name if color_attribute else ''
                size = size_attribute.name if size_attribute else ''
                if size and '-' in size:
                    try:
                        size_start, size_end = map(int, size.split('-'))
                    except ValueError:
                        raise UserError(f"Invalid size range format: {size}")
                else:
                    size_start = size_end = None
                # raise UserError(f"Color: {color}, Size Start: {size_start}, Size End: {size_end}")
                # Get visible sizes for each line
                valid_lines = []
                for line in ratio.line_ids:
                    line_data = {}
                    line_total = 0  # Initialize total for the line
                    for size in active_sizes:
                        # Ensure numeric conversion
                        size_num = int(size.split('_')[1])
                        if ratio.size_start <= size_num <= ratio.size_end:
                            value = float(getattr(line, size, 0.0))
                            line_data[size] = value
                            line_total += value  # Sum the values
                    valid_lines.append(line_data)
                
                packaging_data.append({
                    'name': ratio.name,
                    'colors': color,
                    'packaging': line_total,
                    'sizes': active_sizes,
                    'lines': valid_lines,
                    'sizes_start': size_start,
                    'sizes_end': size_end,
                })
            
            move.packaging_info = json.dumps(packaging_data)

