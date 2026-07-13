from odoo.tests import tagged
from odoo.exceptions import ValidationError

from odoo.addons.jca_payment_method_fee.tests.common import PaymentMethodFeeCommon


@tagged('post_install', '-at_install')
class TestPaymentMethodFeeModel(PaymentMethodFeeCommon):

    def _get_alternative_payment_method(self):
        return self.env['payment.method'].with_context(active_test=False).search([
            ('id', '!=', self.payment_method.id),
        ], limit=1)

    def test_rule_write_excludes_current_record_from_duplicate_scope_check(self):
        other_payment_method = self._get_alternative_payment_method()
        self.assertTrue(other_payment_method)
        self.rule.write({'payment_method_id': other_payment_method.id})
        self.assertEqual(self.rule.payment_method_id, other_payment_method)

    def test_rule_create_allows_different_payment_method(self):
        other_payment_method = self._get_alternative_payment_method()
        self.assertTrue(other_payment_method)
        rule = self.env['jca.payment.method.fee.rule'].create({
            'name': 'Alternative fee',
            'company_id': self.cart.company_id.id,
            'website_id': self.website.id,
            'payment_method_id': other_payment_method.id,
            'fee_percent': 0.05,
            'fee_product_id': self.fee_product.id,
        })
        self.assertEqual(rule.payment_method_id, other_payment_method)

    def test_rule_create_blocks_duplicate_scope(self):
        with self.assertRaisesRegex(
            ValidationError,
            'Only one fee rule is allowed per company, website and payment method.',
        ):
            self.env['jca.payment.method.fee.rule'].create({
                'name': 'Duplicate fee',
                'company_id': self.cart.company_id.id,
                'website_id': self.website.id,
                'payment_method_id': self.payment_method.id,
                'fee_percent': 0.12,
                'fee_product_id': self.fee_product.id,
            })

    def test_rule_create_blocks_duplicate_scope_with_archived_rule(self):
        self.rule.active = False
        with self.assertRaisesRegex(
            ValidationError,
            'Only one fee rule is allowed per company, website and payment method.',
        ):
            self.env['jca.payment.method.fee.rule'].create({
                'name': 'Duplicate archived fee',
                'company_id': self.cart.company_id.id,
                'website_id': self.website.id,
                'payment_method_id': self.payment_method.id,
                'fee_percent': 0.08,
                'fee_product_id': self.fee_product.id,
            })

    def test_fee_percent_accepts_boundaries(self):
        self.rule.fee_percent = 0.0
        self.rule.fee_percent = 1.0
        self.assertEqual(self.rule.fee_percent, 1.0)

    def test_fee_percent_rejects_values_above_hundred(self):
        with self.assertRaisesRegex(
            ValidationError,
            'The fee percentage must be between 0% and 100%.',
        ):
            self.rule.fee_percent = 1.0001

    def test_fee_is_computed_from_tax_included_order_total(self):
        self._set_order_lines_total(self.cart, 200.0)
        self.cart._apply_payment_method_fee(self.payment_method)

        fee_line = self.cart.order_line.filtered('is_payment_fee_line')
        self.assertTrue(fee_line)
        self.assertEqual(fee_line.product_id, self.fee_product)
        expected_fee = self.cart.currency_id.round((self.cart.amount_total - fee_line.price_total) * self.rule.fee_percent)
        self.assertEqual(fee_line.price_unit, expected_fee)
        self.assertEqual(fee_line.payment_fee_percent_snapshot, self.rule.fee_percent)

    def test_fee_line_is_removed_when_no_rule_matches(self):
        self._set_order_lines_total(self.cart, 100.0)
        self.cart._apply_payment_method_fee(self.payment_method)
        self.assertTrue(self.cart.order_line.filtered('is_payment_fee_line'))

        self.rule.active = False
        self.cart._apply_payment_method_fee(self.payment_method)
        self.assertFalse(self.cart.order_line.filtered('is_payment_fee_line'))

    def test_fee_recomputes_when_order_total_changes(self):
        self._set_order_lines_total(self.cart, 100.0)
        self.cart._apply_payment_method_fee(self.payment_method)
        fee_line = self.cart.order_line.filtered('is_payment_fee_line')
        expected_first_fee = self.cart.currency_id.round((self.cart.amount_total - fee_line.price_total) * self.rule.fee_percent)
        self.assertEqual(fee_line.price_unit, expected_first_fee)

        self._set_order_lines_total(self.cart, 250.0)
        self.cart._apply_payment_method_fee(self.payment_method)
        fee_line = self.cart.order_line.filtered('is_payment_fee_line')
        expected_second_fee = self.cart.currency_id.round((self.cart.amount_total - fee_line.price_total) * self.rule.fee_percent)
        self.assertEqual(fee_line.price_unit, expected_second_fee)

    def test_fee_is_computed_from_ratio_percentage(self):
        self.rule.fee_percent = 0.025
        self._set_order_lines_total(self.cart, 200.0)
        self.cart._apply_payment_method_fee(self.payment_method)

        fee_line = self.cart.order_line.filtered('is_payment_fee_line')
        expected_fee = self.cart.currency_id.round((self.cart.amount_total - fee_line.price_total) * 0.025)
        self.assertEqual(fee_line.price_unit, expected_fee)
        self.assertEqual(fee_line.payment_fee_percent_snapshot, 0.025)

    def test_fee_line_keeps_percent_snapshot_when_rule_changes(self):
        self._set_order_lines_total(self.cart, 160.0)
        self.cart._apply_payment_method_fee(self.payment_method)
        fee_line = self.cart.order_line.filtered('is_payment_fee_line')
        fee_line_id = fee_line.id
        self.assertEqual(fee_line.payment_fee_percent_snapshot, 0.10)

        self.rule.fee_percent = 0.30

        self.env.invalidate_all()
        updated_fee_line = self.env['sale.order.line'].browse(fee_line_id)
        self.assertEqual(updated_fee_line.payment_fee_percent_snapshot, 0.10)

    def test_fee_reselection_uses_latest_rule_percent_snapshot(self):
        self._set_order_lines_total(self.cart, 160.0)
        self.cart._apply_payment_method_fee(self.payment_method)
        first_fee_line = self.cart.order_line.filtered('is_payment_fee_line')
        self.assertEqual(first_fee_line.payment_fee_percent_snapshot, 0.10)

        self.rule.fee_percent = 0.25
        self.cart._apply_payment_method_fee(self.payment_method)

        second_fee_line = self.cart.order_line.filtered('is_payment_fee_line')
        self.assertEqual(second_fee_line.payment_fee_percent_snapshot, 0.25)

    def test_cart_update_resets_selected_payment_method_and_fee(self):
        self._set_order_lines_total(self.cart, 120.0)
        self.cart._apply_payment_method_fee(self.payment_method)
        self.assertTrue(self.cart.selected_payment_method_id)
        self.assertTrue(self.cart.order_line.filtered('is_payment_fee_line'))

        self.cart._cart_add(product_id=self.product.id, quantity=1.0)

        self.assertFalse(self.cart.selected_payment_method_id)
        self.assertFalse(self.cart.order_line.filtered('is_payment_fee_line'))

    def test_delivery_change_resets_selected_payment_method_and_fee(self):
        self._set_order_lines_total(self.cart, 80.0)
        self.cart._apply_payment_method_fee(self.payment_method)
        self.assertTrue(self.cart.selected_payment_method_id)
        self.assertTrue(self.cart.order_line.filtered('is_payment_fee_line'))

        other_delivery = self._prepare_carrier(
            self._prepare_carrier_product(name='Alternative carrier product'),
            fixed_price=2.0,
        )
        self.cart._set_delivery_method(other_delivery)

        self.assertFalse(self.cart.selected_payment_method_id)
        self.assertFalse(self.cart.order_line.filtered('is_payment_fee_line'))
