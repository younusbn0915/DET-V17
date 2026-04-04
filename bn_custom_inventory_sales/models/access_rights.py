from odoo import models, api, _
from odoo.exceptions import AccessError,UserError

class ProductTemplate(models.Model):
    _inherit = 'product.template'
    
    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.user.has_group('bn_custom_inventory_sales.group_create_product_vendor'):
            raise AccessError(("Only authorized users can create products."))
        return super().create(vals_list)

class ProductProduct(models.Model):
    _inherit = 'product.product'

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.user.has_group('bn_custom_inventory_sales.group_create_product_vendor'):
            raise AccessError(("Only authorized users can create products."))
        return super().create(vals_list)
    
class ResPartner(models.Model):
    _inherit = 'res.partner'

    @api.model_create_multi
    def create(self, vals_list):
        res=super().create(vals_list)
        if any(vals.get('supplier_rank', 0) > 0 for vals in vals_list):
            # raise UserError(("This action is not allowed. Please contact your administrator."))
            
            if not self.env.user.has_group('bn_custom_inventory_sales.group_create_product_vendor'):
            # Block if any partner in the batch is a vendor (supplier)
                raise AccessError(("Only authorized users can create vendors."))
        return res

# class PurchaseOrder(models.Model):
#     _inherit = 'purchase.order'

#     def action_create_product(self):
#         # Override "New Product" button in PO lines
#         if not self.env.user.has_group('bn_product&vendor_access_rights.group_create_product_vendor'):
#             raise AccessError(_("Creation restricted to authorized users."))
#         return super().action_create_product()