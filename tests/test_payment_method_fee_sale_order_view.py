from lxml import etree

from odoo.tests import tagged

from odoo.addons.jca_payment_method_fee.tests.common import PaymentMethodFeeCommon


@tagged('post_install', '-at_install')
class TestPaymentMethodFeeSaleOrderView(PaymentMethodFeeCommon):

    def test_sale_order_form_has_fee_description_column_after_unit_price(self):
        view = self.env['sale.order'].get_view(view_id=self.env.ref('sale.view_order_form').id, view_type='form')
        arch = etree.fromstring(view['arch'])
        fee_description_field = arch.xpath(
            "//field[@name='order_line']/list/field[@name='price_unit']/following-sibling::field[1]"
        )
        self.assertTrue(fee_description_field)
        self.assertEqual(fee_description_field[0].get('name'), 'payment_fee_description')
        self.assertEqual(fee_description_field[0].get('string'), 'Fee Description')

    def test_fee_line_name_is_mirrored_in_payment_fee_description(self):
        self._set_order_lines_total(self.cart, 100.0)
        self.cart._apply_payment_method_fee(self.payment_method)

        fee_line = self.cart.order_line.filtered('is_payment_fee_line')
        self.assertTrue(fee_line)
        self.assertTrue(fee_line.name)
        self.assertIn(self.payment_method.display_name, fee_line.name)
        self.assertEqual(fee_line.payment_fee_description, fee_line.name)

    def test_non_fee_line_has_empty_payment_fee_description(self):
        regular_line = self.cart.order_line.filtered(lambda line: not line.display_type and not line.is_payment_fee_line)[:1]
        self.assertTrue(regular_line)
        self.assertFalse(regular_line.payment_fee_description)
