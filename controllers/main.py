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
        return self._order_summary_values(order_sudo, **kwargs)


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
