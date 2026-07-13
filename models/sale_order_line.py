from odoo import api, fields, models

from odoo.addons.jca_payment_method_fee.models.sale_order import FEE_CONTEXT_KEY


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    is_payment_fee_line = fields.Boolean(copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        if self.env.context.get(FEE_CONTEXT_KEY):
            return lines
        orders = lines.mapped('order_id').filtered(lambda order: order.selected_payment_method_id)
        for order in orders:
            order._apply_payment_method_fee(order.selected_payment_method_id)
        return lines

    def write(self, vals):
        result = super().write(vals)
        if self.env.context.get(FEE_CONTEXT_KEY):
            return result
        orders = self.mapped('order_id').filtered(lambda order: order.selected_payment_method_id)
        for order in orders:
            order._apply_payment_method_fee(order.selected_payment_method_id)
        return result

    def unlink(self):
        orders = self.mapped('order_id')
        result = super().unlink()
        if self.env.context.get(FEE_CONTEXT_KEY):
            return result
        for order in orders.filtered(lambda so: so.exists() and so.selected_payment_method_id):
            order._apply_payment_method_fee(order.selected_payment_method_id)
        return result
