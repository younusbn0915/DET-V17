from odoo import models, fields, api
from odoo.exceptions import UserError
class StockPicking(models.Model):
    _inherit = 'stock.picking'
    job_no = fields.Char(
        string="Job Number",
        compute="_compute_job_no",
        store=True,
        help="Job number from Sale Order or Manufacturing Order"
    )

    original_product_name = fields.Char(
        string="Original Product", 
        compute="_compute_product_name",
        help="Product variant from parent Manufacturing Order",
        store=True
    )
    
    # sale_order_line_ids = fields.Many2many(
    #     'sale.order.line',
    #     string='Sale Order Lines',
    #     compute='_compute_sale_order_line_ids',
    #     store=True
    # )

    # @api.depends('move_ids.sale_line_id')
    # def _compute_sale_order_line_ids(self):
    #     for picking in self:
    #         # Collect all unique sale order lines from moves
    #         sale_lines = picking.move_ids.mapped('sale_line_id').filtered()
    #         picking.sale_order_line_ids = sale_lines

    # @api.model
    # def create(self, vals):
    #     picking = super().create(vals)
    #     # raise UserError(str(picking))
    #     origin = vals.get('origin', '')
        
    #     # First try to get from parent manufacturing order
    #     if origin:
    #         # Handle cases where origin might be "MO0001: Material"
    #         mo_name = origin.split(':')[0].strip()
    #         mo = self.env['mrp.production'].search(
    #             [('name', '=', mo_name)], 
    #             limit=1
    #         )
    #         if mo:
    #             picking.write({
    #                 # 'job_no': mo.job_no,
    #                 'original_product_name': mo.original_product_name
    #             })
    #     return picking
    
    @api.depends('origin')
    def _compute_product_name(self):
        for picking in self:
            original_product_name = ""
            # Check if origin is a Sale Order
            if picking.origin:
                sale_order = self.env['sale.order'].search(
                    [('name', '=', picking.origin.split(':')[0].strip())], 
                    limit=1
                )
                if sale_order:
                    job_no = sale_order.job_no
                else:
                    # Fallback to Manufacturing Order
                    mo = self.env['mrp.production'].search(
                        [('name', '=', picking.origin.split(':')[0].strip())], 
                        limit=1
                    )
                    if mo:
                        original_product_name = mo.original_product_name
            picking.original_product_name = original_product_name
            

    
    @api.depends('origin')
    def _compute_job_no(self):
        for picking in self:
            job_no = False
            # Check if origin is a Sale Order
            if picking.origin:
                sale_order = self.env['sale.order'].search(
                    [('name', '=', picking.origin.split(':')[0].strip())], 
                    limit=1
                )
                if sale_order:
                    job_no = sale_order.job_no
                else:
                    # Fallback to Manufacturing Order
                    mo = self.env['mrp.production'].search(
                        [('name', '=', picking.origin.split(':')[0].strip())], 
                        limit=1
                    )
                    if mo:
                        job_no = mo.job_no
            picking.job_no = job_no

    
