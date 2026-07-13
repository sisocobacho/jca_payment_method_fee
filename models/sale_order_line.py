from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    is_payment_fee_line = fields.Boolean(copy=False)
    payment_fee_percent_snapshot = fields.Float(
        digits=(16, 4),
        copy=False,
        help='Applied payment fee percentage ratio snapshot (for example, 0.1 = 10%).',
    )
