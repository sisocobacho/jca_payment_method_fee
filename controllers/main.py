from odoo import _
from odoo.exceptions import AccessError, MissingError, ValidationError
from odoo.http import request, route

from odoo.addons.website_sale.controllers import delivery
from odoo.addons.website_sale.controllers import payment as website_sale_payment


class PaymentMethodFeeCheckout(delivery.Delivery):

    @route('/shop/set_payment_method_fee', type='jsonrpc', auth='public', website=True)
    def shop_set_payment_method_fee(self, payment_method_id=None, **kwargs):
        if not (order_sudo := request.cart):
            return {}

        payment_method = request.env['payment.method'].sudo().browse(int(payment_method_id or 0)).exists()
        order_sudo._apply_payment_method_fee(payment_method)
        values = self._order_summary_values(order_sudo, **kwargs)
        values['cart_summary_html'] = self._render_cart_summary_html(order_sudo)
        values['fee_info'] = self._get_payment_fee_info(order_sudo, payment_method)
        return values

    def _render_cart_summary_html(self, order_sudo):
        return request.env['ir.ui.view']._render_template(
            'website_sale.cart_summary_content',
            {'website_sale_order': order_sudo},
        )

    def _get_payment_fee_info(self, order_sudo, payment_method):
        fee_line = order_sudo._get_payment_fee_lines()[:1]
        if not fee_line or not payment_method:
            return {'has_fee': False, 'message': ''}
        Monetary = request.env['ir.qweb.field.monetary']
        fee_amount_html = Monetary.value_to_html(
            fee_line.price_total,
            {'display_currency': order_sudo.currency_id},
        )
        percent_text = f"{(fee_line.payment_fee_percent_snapshot or 0.0) * 100.0:.2f}"
        message = _(
            'A %(percent)s%% fee (%(amount)s) applies for paying with %(method)s.',
            percent=percent_text,
            amount=fee_amount_html,
            method=payment_method.display_name,
        )
        return {
            'has_fee': True,
            'message': message,
            'percent_text': percent_text,
            'amount_html': fee_amount_html,
            'method_name': payment_method.display_name,
        }


class PaymentMethodFeePortal(website_sale_payment.PaymentPortal):

    @route('/shop/payment/transaction/<int:order_id>', type='jsonrpc', auth='public', website=True)
    def shop_payment_transaction(self, order_id, access_token, **kwargs):
        try:
            order_sudo = self._document_check_access('sale.order', order_id, access_token)
        except MissingError:
            raise
        except AccessError as e:
            raise ValidationError(_('The access token is invalid.')) from e

        payment_method = request.env['payment.method'].sudo().browse(int(kwargs.get('payment_method_id') or 0)).exists()
        order_sudo._apply_payment_method_fee(payment_method)
        kwargs['amount'] = order_sudo.amount_total
        return super().shop_payment_transaction(order_id, access_token, **kwargs)

    def _validate_transaction_for_order(self, transaction, sale_order):
        payment_method = transaction.payment_method_id
        sale_order._apply_payment_method_fee(payment_method)
        super()._validate_transaction_for_order(transaction, sale_order)
