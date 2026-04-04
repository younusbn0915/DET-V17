from odoo import models, fields, api
from odoo.exceptions import ValidationError,AccessError

class PackagingRatio(models.Model):
    _name = 'packaging.ratio'
    _description = 'Packaging Ratio'

    colors = fields.Selection(
        [("Single Color", "Single Color")],
        string="Color",
        default="Single Color",
    )
    name = fields.Char(
        string='Name',
        required=True,
        help='Name of the packaging ratio.'
    )
    
    description = fields.Text(
        string='Description',
        help='Description of the packaging ratio.'
    )
    total_lines = fields.Integer(string="Total Lines", compute="_compute_total_lines")

    size_start = fields.Integer(
        string='Size Start',
        help='Start of the size range (e.g., 1)'
    )
    size_end = fields.Integer(
        string='Size End',
        help='End of the size range (e.g., 6)'
    )
    packaging = fields.Integer(
        string='Packaging Capacity',
        required=True,
        help='Packaging capacity must be between 6 and 12.'
    )
    line_ids = fields.One2many('packaging.ratio.line', 'packaging_ratio_id', string='Lines')

    @api.onchange('size_start', 'size_end', 'colors')
    def _onchange_size_range(self):
        """Create only one line."""
        if not self.line_ids:
            self.line_ids = [(0, 0, {})]  # Add a single new line if none exist

    @api.constrains('packaging', 'line_ids')
    def _check_packaging_and_line_items(self):
        """Validate packaging capacity and sum of line items."""
        for record in self:

            total_line_sum = sum(
                line.size_6 + line.size_7 + line.size_8 + line.size_9 + line.size_10 + line.size_11 
                for line in record.line_ids
            )
            record.total_lines = total_line_sum

            if total_line_sum > record.packaging:
                raise ValidationError(
                    "The sum of all line items cannot exceed the packaging capacity."
                )

class PackagingRatioLine(models.Model):
    _name = 'packaging.ratio.line'
    _description = 'Packaging Ratio Line'

    packaging_ratio_id = fields.Many2one('packaging.ratio', string='Packaging Ratio', ondelete='cascade')
    
    size_6 = fields.Integer(string="Size 6", default=0)
    size_7 = fields.Integer(string="Size 7", default=0)
    size_8 = fields.Integer(string="Size 8", default=0)
    size_9 = fields.Integer(string="Size 9", default=0)
    size_10 = fields.Integer(string="Size 10", default=0)
    size_11 = fields.Integer(string="Size 11", default=0)
    # Visibility flags for size fields
    show_size_6 = fields.Boolean(compute="_compute_show_sizes", store=False)
    show_size_7 = fields.Boolean(compute="_compute_show_sizes", store=False)
    show_size_8 = fields.Boolean(compute="_compute_show_sizes", store=False)
    show_size_9 = fields.Boolean(compute="_compute_show_sizes", store=False)
    show_size_10 = fields.Boolean(compute="_compute_show_sizes", store=False)
    show_size_11 = fields.Boolean(compute="_compute_show_sizes", store=False)

    @api.depends('packaging_ratio_id.size_start', 'packaging_ratio_id.size_end')
    def _compute_show_sizes(self):
        for line in self:
            start = line.packaging_ratio_id.size_start
            end = line.packaging_ratio_id.size_end
            # Compute visibility based on the count of sizes in the range
            if start and end and start <= end:
                size_count = end - start + 1
                for i in range(1, 7):  # Sizes 1 to 6
                    visible = i <= size_count
                    setattr(line, f'show_size_{i + 5}', visible)  # Map size 1-6 to size_6 to size_11
            else:
                # Hide all sizes if range not properly set
                for i in range(1, 7):
                    setattr(line, f'show_size_{i + 5}', False)

class ProductTemplate(models.Model):
    _inherit = 'product.template'
    
    packaging_ratio_id = fields.Many2one(
        'packaging.ratio',       # Related model
        string='Packaging Ratio',
        help='Packaging ratio associated with this product.'
    )
