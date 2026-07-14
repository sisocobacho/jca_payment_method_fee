from unittest.mock import patch

from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.jca_payment_method_fee.controllers.main import PaymentMethodFeeCheckout
from odoo.addons.jca_payment_method_fee.tests.common import PaymentMethodFeeCommon
from odoo.addons.website_sale.tests.common import MockRequest


@tagged('post_install', '-at_install')
class TestPaymentMethodFeeController(PaymentMethodFeeCommon):

    def test_set_payment_method_fee_route_updates_order_total(self):
        with MockRequest(self.env, website=self.website, sale_order_id=self.cart.id):
            summary = self.make_jsonrpc_request(
                self._build_url('/shop/set_payment_method_fee'),
                {'payment_method_id': self.payment_method.id},
            )

        self.assertIsInstance(summary, dict)

    @mute_logger('odoo.addons.payment.controllers.portal')
    def test_shop_payment_transaction_applies_fee_before_amount_check(self):
        url = self._build_url(f'/shop/payment/transaction/{self.cart.id}')
        route_kwargs = self._portal_payment_values()

        with patch(
            'odoo.addons.payment.models.payment_transaction.PaymentTransaction._get_processing_values',
            return_value={'state': 'draft'},
        ):
            self.make_jsonrpc_request(url, route_kwargs)

        self.assertTrue(self.cart.order_line.filtered('is_payment_fee_line'))

    def test_fee_is_removed_for_missing_payment_method(self):
        self.cart._apply_payment_method_fee(self.payment_method)
        self.assertTrue(self.cart.order_line.filtered('is_payment_fee_line'))
        self.cart._apply_payment_method_fee(self.env['payment.method'])
        self.assertFalse(self.cart.order_line.filtered('is_payment_fee_line'))

    def test_set_payment_method_fee_route_returns_cart_summary_snippet_and_fee_info(self):
        self._set_order_lines_total(self.cart, 200.0)
        controller = PaymentMethodFeeCheckout()
        with MockRequest(self.env, website=self.website, sale_order_id=self.cart.id):
            summary = controller.shop_set_payment_method_fee(
                payment_method_id=self.payment_method.id,
            )

        self.assertIsInstance(summary, dict)
        self.assertIn('cart_summary_html', summary)
        self.assertTrue(summary['cart_summary_html'])
        cart_html = summary['cart_summary_html']
        if isinstance(cart_html, bytes):
            cart_html = cart_html.decode()
        self.assertIn(self.fee_product.name, cart_html)
        self.assertIn('fee_info', summary)
        self.assertTrue(summary['fee_info'].get('has_fee'))
        self.assertIn(self.payment_method.display_name, summary['fee_info'].get('message') or '')

    def test_set_payment_method_fee_route_without_fee_returns_no_fee_info(self):
        self._set_order_lines_total(self.cart, 200.0)
        controller = PaymentMethodFeeCheckout()
        with MockRequest(self.env, website=self.website, sale_order_id=self.cart.id):
            summary = controller.shop_set_payment_method_fee(payment_method_id=0)

        self.assertIsInstance(summary, dict)
        self.assertIn('fee_info', summary)
        self.assertFalse(summary['fee_info'].get('has_fee'))
        self.assertIn('cart_summary_html', summary)
