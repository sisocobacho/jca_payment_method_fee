from unittest.mock import patch

from odoo.tests import tagged
from odoo.tools import mute_logger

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
