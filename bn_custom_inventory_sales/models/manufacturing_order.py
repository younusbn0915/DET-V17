from odoo import models, fields, api
from odoo.exceptions import UserError
class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    job_no = fields.Char(string="Job Number")
    original_product_name = fields.Char(
        string="Original Product", 
        help="Full name of the product variant from the original Sale Order",
        store=True
    )
    sequence_no = fields.Char(
    string="Sequence Number",
    help="Unique sequence number for the MO based on the Sale Order Line",
    store=True
)
    qty_on_hand = fields.Float(
        string='On Hand Quantity',
        related='product_id.qty_available',
        readonly=True
    )
    # sale_line_id = fields.Many2one(
    #     comodel_name='sale.order.line',
    #     string='Sale Order Line',
    #     compute='_compute_sale_line_id',
    #     store=True
    # )

    # @api.depends('origin')
    # def _compute_sale_line_id(self):
    #     for mo in self:
    #         sale_order_line = self.env['sale.order.line'].search([
    #             ('order_id.name', '=', mo.origin)
    #         ], limit=1)
    #         mo.sale_line_id = sale_order_line.id if sale_order_line else False
    # @api.model
    # def create(self, vals):
    #     mo = super().create(vals)
        
    #     if not mo.job_no or not mo.sequence_no or not mo.original_product_name:
    #         if mo.origin:
    #             # Try to get the Sale Order from the origin
    #             sale_order = self.env['sale.order'].search([
    #                 ('name', 'ilike', mo.origin),
    #             ], limit=1)
    #             if sale_order:
    #                 # Assign the Sale Order's job_no to the MO
    #                 if not mo.job_no and sale_order.job_no:
    #                     mo.job_no = sale_order.job_no
                    
    #                 # Find the matching Sale Order Line for the MO's product, ordered by sequence
    #                 so_lines = self.env['sale.order.line'].search([
    #                     ('order_id', '=', sale_order.id),
    #                 ], order='sequence, id')
    #                 for index, so_line in enumerate(so_lines, start=1):
    #                     if so_line.product_id.id == mo.product_id.id:
    #                         # Assign sequence-based job number
    #                         sequence = f"{sale_order.job_no}-{index}"
    #                         mo.sequence_no = sequence
    #                         mo.job_no = sale_order.job_no
    #                         # Use display_name for full variant info
    #                         if not mo.original_product_name:
    #                             mo.original_product_name = so_line.product_id.display_name
    #                         break
                
    #             # If no Sale Order Line matches, check for a parent MO
    #             if not mo.job_no or not mo.sequence_no or not mo.original_product_name:
    #                 parent_mo_name = mo.origin.split(':')[0].strip()
    #                 parent_mo = self.search([
    #                     ('name', '=', parent_mo_name)
    #                 ], limit=1)
    #                 if parent_mo:
    #                     # Inherit job_no from parent if missing
    #                     if not mo.job_no and parent_mo.job_no:
    #                         mo.job_no = parent_mo.job_no
    #                     # Generate child sequence based on parent's sequence
    #                     if not mo.sequence_no and parent_mo.sequence_no:
    #                         parent_sequence = parent_mo.sequence_no
    #                         parent_parts = parent_sequence.split('-')
    #                         # Find existing children sequences to determine next suffix
    #                         children = self.env['mrp.production'].search([
    #                             ('sequence_no', '=like', f'{parent_sequence}-%'),
    #                             ('id', '!=', mo.id)
    #                         ])
    #                         max_suffix = 0
    #                         for child in children:
    #                             child_parts = child.sequence_no.split('-')
    #                             if (len(child_parts) > len(parent_parts) and 
    #                                 child_parts[:len(parent_parts)] == parent_parts):
    #                                 suffix_part = child_parts[len(parent_parts)]
    #                                 if suffix_part.isdigit():
    #                                     max_suffix = max(max_suffix, int(suffix_part))
    #                         next_suffix = max_suffix + 1
    #                         mo.sequence_no = f"{parent_sequence}-{next_suffix}"
    #                     # Inherit original product name from parent if missing
    #                     if not mo.original_product_name and parent_mo.original_product_name:
    #                         mo.original_product_name = parent_mo.original_product_name
        
    #     return mo

    # def action_confirm(self):
    #     """Confirm MOs and ensure child MOs inherit necessary fields."""
    #     res = super().action_confirm()
    #     mos_to_process = self
    #     processed_mos = self.env['mrp.production']
        
    #     while mos_to_process:
    #         child_mos = self.env['mrp.production'].search([
    #             ('origin', 'in', mos_to_process.mapped('name')),
    #             ('id', 'not in', processed_mos.ids)
    #         ])
            
    #         for parent_mo in mos_to_process:
    #             children = child_mos.filtered(lambda m: parent_mo.name in m.origin)
    #             # Propagate job_no and original_product_name to children
    #             if parent_mo.job_no:
    #                 children.write({'job_no': parent_mo.job_no})
    #             if parent_mo.original_product_name:
    #                 children.write({'original_product_name': parent_mo.original_product_name})
    #             # Note: Sequence is handled during creation, so no need to propagate here
            
    #         processed_mos += mos_to_process
    #         mos_to_process = child_mos
        
    #     return res
    
    
    @api.model
    def create(self, vals):
        mo = super().create(vals)
        # Get origin from vals if not already set
        origin = mo.origin or vals.get('origin', '')
        origin = str(origin) if not isinstance(origin, str) else origin
        
        # origin = mo.origin or vals.get('origin', '')
        
        if not mo.job_no or not mo.sequence_no:
            if origin:
                # First try to get from sale order
                sale_order = self.env['sale.order'].search([
                    ('name', '=', origin)
                ], limit=1)
                
                if sale_order:
                    # Get job_no from sale order if missing
                    if not mo.job_no and sale_order.job_no:
                        mo.job_no = sale_order.job_no
                        
                    # Find matching sale order line by product
                    so_line = self.env['sale.order.line'].search([
                        ('order_id', '=', sale_order.id),
                        ('product_id', '=', mo.product_id.id)
                    ], order='sequence', limit=1)
                    
                    if so_line:
                        # Get line index from ordered sale order lines
                        ordered_lines = sale_order.order_line.sorted('sequence')
                        line_index = ordered_lines.ids.index(so_line.id) + 1
                        sequence = f"{sale_order.job_no}-{line_index}"
                        
                        # Only set if not already defined
                        if not mo.sequence_no:
                            mo.sequence_no = sequence
                        if not mo.original_product_name:
                            mo.original_product_name = so_line.product_id.display_name

                # 
                # If no sale order link found, check parent MO
                if not mo.sequence_no and not sale_order:
                    parent_mo = self.env['mrp.production'].search([
                        ('name', '=', origin.split(':')[0].strip())
                    ], limit=1)
                    
                    if parent_mo:
                        # Direct inheritance without suffix
                        if parent_mo.sequence_no:
                            mo.sequence_no = parent_mo.sequence_no
                        if parent_mo.job_no:
                            mo.job_no = parent_mo.job_no
                        # if parent_mo.original_product_name:
                        # raise UserError(parent_mo.product_id.display_name)
                        mo.original_product_name = parent_mo.original_product_name or parent_mo.product_id.display_name

        return mo