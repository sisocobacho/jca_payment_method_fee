from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    is_payment_fee_line = fields.Boolean(copy=False)
