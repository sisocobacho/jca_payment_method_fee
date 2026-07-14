from odoo import fields, models


FEE_CONTEXT_KEY = 'skip_payment_method_fee_recompute'


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    selected_payment_method_id = fields.Many2one(
        'payment.method',
        copy=False,
        help='Payment method selected by the customer during checkout.',
    )

    def _get_payment_fee_rule(self, payment_method):
        self.ensure_one()
        payment_method = payment_method.exists()
        if not payment_method:
            return self.env['jca.payment.method.fee.rule']
        website = self.website_id
        domain = [
            ('active', '=', True),
            ('company_id', '=', self.company_id.id),
            ('payment_method_id', '=', payment_method.id),
        ]
        if website:
            domain += ['|', ('website_id', '=', website.id), ('website_id', '=', False)]
        else:
            domain += [('website_id', '=', False)]
        return self.env['jca.payment.method.fee.rule'].search(domain, order='website_id desc, sequence, id', limit=1)

    def _get_payment_fee_lines(self):
        self.ensure_one()
        return self.order_line.filtered('is_payment_fee_line')

    def _remove_payment_fee_line(self):
        for order in self:
            order.with_context(**{FEE_CONTEXT_KEY: True})._get_payment_fee_lines().unlink()

    def _reset_payment_method_fee_selection(self):
        for order in self:
            if order.selected_payment_method_id:
                order.selected_payment_method_id = False
            order._remove_payment_fee_line()

    def _compute_payment_method_fee_amount(self, payment_method, rule=None):
        self.ensure_one()
        payment_method = payment_method.exists()
        if not payment_method:
            return 0.0, self.env['jca.payment.method.fee.rule']
        rule = (rule or self._get_payment_fee_rule(payment_method)).exists()
        if not rule:
            return 0.0, self.env['jca.payment.method.fee.rule']
        fee_lines = self._get_payment_fee_lines()
        base_amount = self.amount_total - sum(fee_lines.mapped('price_total'))
        fee_amount = self.currency_id.round(base_amount * rule.fee_percent)
        return max(fee_amount, 0.0), rule

    def _prepare_payment_fee_line_vals(self, payment_method, fee_amount, rule):
        self.ensure_one()
        taxes = rule.fee_product_id.taxes_id._filter_taxes_by_company(self.company_id)
        if self.fiscal_position_id:
            taxes = self.fiscal_position_id.map_tax(taxes)
        sequence = (self.order_line[-1].sequence + 1) if self.order_line else 10
        return {
            'order_id': self.id,
            'product_id': rule.fee_product_id.id,
            'name': self._get_payment_fee_line_name(payment_method, rule.fee_percent),
            'product_uom_qty': 1.0,
            'price_unit': fee_amount,
            'tax_ids': [(6, 0, taxes.ids)],
            'is_payment_fee_line': True,
            'payment_fee_percent_snapshot': rule.fee_percent,
            'sequence': sequence,
        }

    def _get_payment_fee_line_name(self, payment_method, fee_percent):
        self.ensure_one()
        payment_method = payment_method.exists()
        percent_text = f"{fee_percent * 100.0:.2f}"
        if payment_method:
            return self.env._(
                'Payment fee via %(method)s (%(percent)s%%)',
                method=payment_method.display_name,
                percent=percent_text,
            )
        return self.env._('Payment fee (%(percent)s%%)', percent=percent_text)

    def _apply_payment_method_fee(self, payment_method):
        for order in self:
            payment_method = payment_method.exists()
            order.selected_payment_method_id = payment_method
            order._remove_payment_fee_line()
            fee_amount, rule = order._compute_payment_method_fee_amount(payment_method)
            if rule and not order.currency_id.is_zero(fee_amount):
                self.env['sale.order.line'].with_context(**{FEE_CONTEXT_KEY: True}).create(
                    order._prepare_payment_fee_line_vals(payment_method, fee_amount, rule)
                )

    def _set_delivery_method(self, delivery_method, rate=None):
        previous_carriers = {order.id: order.carrier_id.id for order in self}
        result = super()._set_delivery_method(delivery_method, rate=rate)
        if self.env.context.get(FEE_CONTEXT_KEY):
            return result
        for order in self:
            previous_carrier_id = previous_carriers.get(order.id)
            if previous_carrier_id != order.carrier_id.id:
                order._reset_payment_method_fee_selection()
        return result

    def _verify_cart_after_update(self):
        result = super()._verify_cart_after_update()
        if not self.env.context.get(FEE_CONTEXT_KEY):
            self._reset_payment_method_fee_selection()
        return result
