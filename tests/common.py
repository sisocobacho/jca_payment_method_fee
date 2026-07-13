from odoo.fields import Command

from odoo.addons.payment.tests.http_common import PaymentHttpCommon
from odoo.addons.website_sale.tests.common import WebsiteSaleCommon


class PaymentMethodFeeCommon(PaymentHttpCommon, WebsiteSaleCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.provider = cls.dummy_provider
        cls.fee_product = cls.env.ref('jca_payment_method_fee.product_template_payment_method_fee').product_variant_id
        cls.rule = cls.env['jca.payment.method.fee.rule'].create({
            'name': 'Card fee',
            'company_id': cls.cart.company_id.id,
            'website_id': cls.website.id,
            'payment_method_id': cls.payment_method.id,
            'fee_percent': 10.0,
            'fee_product_id': cls.fee_product.id,
        })
        cls.cart._set_delivery_method(cls.free_delivery)

    def _portal_payment_values(self):
        return {
            'provider_id': self.provider.id,
            'payment_method_id': self.payment_method.id,
            'token_id': None,
            'flow': 'redirect',
            'tokenization_requested': False,
            'landing_route': '/shop/payment/validate',
            'access_token': self.cart._portal_ensure_token(),
        }

    def _remove_fee_lines(self, order):
        order.order_line.filtered('is_payment_fee_line').with_context(skip_payment_method_fee_recompute=True).unlink()

    def _set_order_lines_total(self, order, amount):
        self._remove_fee_lines(order)
        order.order_line.filtered(lambda line: not line.display_type and not line.is_payment_fee_line).unlink()
        order.write({
            'order_line': [
                Command.create({
                    'product_id': self.product.id,
                    'product_uom_qty': 1.0,
                    'price_unit': amount,
                }),
            ],
        })
