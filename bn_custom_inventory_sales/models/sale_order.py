from odoo import api, fields, models 
from odoo import models, fields, api
from odoo.exceptions import ValidationError,UserError

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    job_no = fields.Char(string='Job No', required=True, unique=True)
    
    customer_delivery_count = fields.Integer(
        string='Customer Deliveries', 
        compute='_compute_delivery_counts'
    )
    other_delivery_count = fields.Integer(
        string='Other Deliveries', 
        compute='_compute_delivery_counts'
    )

    @api.depends('picking_ids')
    def _compute_delivery_counts(self):
        for order in self:
            # Filter customer deliveries (e.g., outgoing pickings)
            customer_pickings = order.picking_ids.filtered(
                lambda p: p.picking_type_id.code == 'outgoing'
            )
            order.customer_delivery_count = len(customer_pickings)
            order.other_delivery_count = len(order.picking_ids) - len(customer_pickings)
    
    # def action_view_mrp_production(self):
    #     action = super().action_view_mrp_production()
    #     # Force tree view and group by sale_line_id
    #     action.update({
    #         'view_mode': 'tree,form',
    #         'views': [(False, 'tree'), (False, 'form')],
    #         'context': {'group_by': 'sale_line_id'}
    #     })
    #     return action
    
    def action_view_customer_deliveries(self):
        self.ensure_one()
        # Filter outgoing pickings (customer deliveries)
        customer_pickings = self.picking_ids.filtered(
            lambda p: p.picking_type_id.code == 'outgoing'
        )
        action = self.env.ref('stock.action_picking_tree_all').read()[0]
        action.update({
            'domain': [('id', 'in', customer_pickings.ids)],
            'context': {'default_partner_id': self.partner_id.id},
        })
        return action

    def action_view_other_deliveries(self):
        self.ensure_one()
        # Group other deliveries by sale order line
        other_pickings = self.picking_ids.filtered(
            lambda p: p.picking_type_id.code != 'outgoing'
        )
        action = self.env.ref('stock.action_picking_tree_all').read()[0]
        action.update({
            'domain': [('id', 'in', other_pickings.ids)],
            'context': {'default_partner_id': self.partner_id.id},
        })
        return action

    def action_confirm(self):
        """Override the action_confirm method to add custom logic."""
        for order in self:
            if not order.job_no:
                raise ValidationError("Job No must be set before confirming the sale order.")
            
            # Check for unique Job No
            existing = self.search([
                ('job_no', '=', order.job_no),
                ('id', '!=', order.id)
            ], limit=1)
            if existing:
                raise ValidationError(
                    f"The Job No '{order.job_no}' must be unique. It is already assigned to another Sale Order."
                )
            
            # Check size start and end range consistency
            size_start = None
            size_end = None
            for line in order.order_line:
                product = line.product_id
                if product:
                    # Extract size range from product attributes
                    size_attribute = product.product_template_attribute_value_ids.filtered(
                        lambda v: v.attribute_id.name == 'Size'
                    )
                    size = size_attribute.name if size_attribute else ''
                    # raise UserError(f"Size: {size}")
                    if size and '-' in size:
                        try:
                            line_size_start, line_size_end = map(int, size.split('-'))
                        except ValueError:
                            raise ValidationError(
                                f"Invalid size range format for product '{product.display_name}': {size}"
                            )
                    else:
                        raise ValidationError(
                            f"Product '{product.display_name}' does not have a valid size range."
                        )
                    
                    # Initialize size range for the first product
                    if size_start is None and size_end is None:
                        size_start = line_size_start
                        size_end = line_size_end
                    else:
                        # Validate size range consistency
                        if size_start != line_size_start or size_end != line_size_end:
                            raise ValidationError(
                                f"All products in the sale order must have the same size range. "
                                f"Mismatch found for product '{product.display_name}' "
                                f"(Size Start: {line_size_start}, Size End: {line_size_end})."
                            )
        
        return super(SaleOrder, self).action_confirm()





    

class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'
    
    brand_id = fields.Many2one('product.brand', string='Brand Name')
    product_image = fields.Binary(
        related='product_id.image_128',
        string="Product Image",
        store=True,
        readonly=True
    )
    packaging_ratio_id = fields.Many2one(
        'packaging.ratio',
        string='Packaging Ratio',
        help='Packaging ratio associated with this product.'
    )

    @api.onchange('product_id')
    def _onchange_product_id_set_packaging_ratio(self):
        if self.product_id:
            self.packaging_ratio_id = self.product_id.packaging_ratio_id

