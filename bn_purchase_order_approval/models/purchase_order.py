from odoo import models, fields ,api
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'



   
    hide_confirm_button = fields.Boolean('Hide Confirm Button', default=False)
    
    state = fields.Selection([
        ('draft', "RFQ"),
        ('sent', "RFQ sent"), 
        ('Sent_for_approval', "pending"),  # Custom state
        ('to approve', "TO approve"),  # Custom state in correct order
        ('purchase', "Purchase Order"),
        ('done', "locked"),
        ('cancel', "Cancelled"),
    ], string="Status", tracking=True, required=True, default='draft')



    partner_category_id = fields.Many2many(
        comodel_name='res.partner.category',
        compute='_compute_partner_category_id',
        string='Vendor Tags',
        store= True  # we don't need to store this
    )
    @api.depends('partner_id.category_id')
    def _compute_partner_category_id(self):
        for order in self:
            ids = []
            for category in order.partner_id.category_id:
                ids.append(category.id)
            order.partner_category_id = [(6, 0, ids)]
            # This will set the partner_category_id to the same categories as the partner_id
            order.partner_category_id = order.partner_id.category_id
            # raise UserError(str(order.partner_category_id))















   
    def action_custom_button(self):
        for order in self:
            order.state = 'Sent_for_approval'
    
    def manager_button(self):
        for order in self:
            if order.state == 'Sent_for_approval':
                order.state = 'draft'
                order.hide_confirm_button = True
                order.button_confirm()