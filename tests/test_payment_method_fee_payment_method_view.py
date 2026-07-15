from lxml import etree

from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPaymentMethodFeePaymentMethodView(TransactionCase):

    def _get_payment_method_form_arch(self):
        view = self.env['payment.method'].get_view(
            view_id=self.env.ref('payment.payment_method_form').id,
            view_type='form',
        )
        return etree.fromstring(view['arch'])

    def test_fee_rules_tab_is_inline_editable_in_payment_method_form(self):
        arch = self._get_payment_method_form_arch()
        fee_rules_fields = arch.xpath("//page[@name='jca_fee_rules']/field[@name='payment_fee_rule_ids']")

        self.assertTrue(fee_rules_fields)
        self.assertNotEqual(fee_rules_fields[0].get('readonly'), '1')

        fee_rules_list = fee_rules_fields[0].xpath('./list')
        self.assertTrue(fee_rules_list)
        self.assertEqual(fee_rules_list[0].get('editable'), 'bottom')

    def test_fee_rules_inline_list_contains_required_fields_for_creation(self):
        arch = self._get_payment_method_form_arch()
        fee_rules_list = arch.xpath("//page[@name='jca_fee_rules']/field[@name='payment_fee_rule_ids']/list")

        self.assertTrue(fee_rules_list)
        field_names = [field.get('name') for field in fee_rules_list[0].xpath('./field')]
        expected_fields = (
            'name',
            'fee_percent',
            'fee_product_id',
            'website_id',
            'company_id',
            'active',
        )
        for field_name in expected_fields:
            self.assertIn(field_name, field_names)

        self.assertNotIn('payment_method_id', field_names)

        fee_percent_field = fee_rules_list[0].xpath("./field[@name='fee_percent']")
        self.assertTrue(fee_percent_field)
        self.assertEqual(fee_percent_field[0].get('widget'), 'percentage')

    def test_ecommerce_payment_methods_menu_contains_payment_method_fees_entry(self):
        menu = self.env.ref('jca_payment_method_fee.menu_jca_payment_method_fee_rule_ecommerce')
        parent_menu = self.env.ref('website_sale.menu_ecommerce_settings')
        payment_methods_menu = self.env.ref('website_sale.menu_ecommerce_payment_methods')
        action = self.env.ref('jca_payment_method_fee.action_jca_payment_method_fee_rule')

        self.assertEqual(menu.parent_id, parent_menu)
        self.assertEqual(menu.action, action)
        self.assertIn(self.env.ref('base.group_system'), menu.group_ids)
        self.assertGreater(menu.sequence, payment_methods_menu.sequence)

    def test_invoicing_online_payments_contains_payment_method_fees_entry(self):
        menu = self.env.ref('jca_payment_method_fee.menu_jca_payment_method_fee_rule')
        parent_menu = self.env.ref('account.root_payment_menu')
        payment_methods_menu = self.env.ref('account_payment.payment_method_menu')
        action = self.env.ref('jca_payment_method_fee.action_jca_payment_method_fee_rule')

        self.assertEqual(menu.parent_id, parent_menu)
        self.assertEqual(menu.action, action)
        self.assertIn(self.env.ref('base.group_system'), menu.group_ids)
        self.assertGreater(menu.sequence, payment_methods_menu.sequence)
