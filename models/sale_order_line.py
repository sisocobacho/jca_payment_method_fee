from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    is_payment_fee_line = fields.Boolean(copy=False)
    payment_fee_percent_snapshot = fields.Float(
        digits=(16, 4),
        copy=False,
        help='Applied payment fee percentage ratio snapshot (for example, 0.1 = 10%).',
    )
    payment_fee_description = fields.Char(
        compute='_compute_payment_fee_description',
        store=True,
    )

    def _get_payment_fee_line_name(self):
        self.ensure_one()
        return self.order_id._get_payment_fee_line_name(
            self.order_id.selected_payment_method_id,
            self.payment_fee_percent_snapshot,
        )

    @api.depends(
        'product_id',
        'linked_line_id',
        'linked_line_ids',
        'is_payment_fee_line',
        'payment_fee_percent_snapshot',
        'order_id.selected_payment_method_id',
    )
    def _compute_name(self):
        fee_lines = self.filtered('is_payment_fee_line')
        super(SaleOrderLine, self - fee_lines)._compute_name()
        for line in fee_lines:
            line.name = line._get_payment_fee_line_name()

    @api.depends('is_payment_fee_line', 'name')
    def _compute_payment_fee_description(self):
        for line in self:
            line.payment_fee_description = line.name if line.is_payment_fee_line else False

    def _get_line_header(self):
        self.ensure_one()
        if self.is_payment_fee_line:
            return self.name
        return super()._get_line_header()
