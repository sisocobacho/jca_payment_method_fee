from odoo import api, fields, models
from odoo.exceptions import ValidationError


class PaymentMethodFeeRule(models.Model):
    _name = 'jca.payment.method.fee.rule'
    _description = 'Payment Method Fee Rule'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(
        'res.company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    website_id = fields.Many2one('website', check_company=True)
    payment_method_id = fields.Many2one('payment.method', required=True, ondelete='cascade')
    fee_percent = fields.Float(required=True, digits=(16, 4), help='Ratio applied to the order total including taxes (for example, 0.1 = 10%).')
    fee_product_id = fields.Many2one(
        'product.product',
        required=True,
        domain=[('sale_ok', '=', False), ('type', '=', 'service')],
        default=lambda self: self.env.ref('product.product_product_4', raise_if_not_found=False),
        check_company=True,
    )

    _jca_payment_method_fee_rule_unique_scope = models.Constraint(
        'UNIQUE(company_id, website_id, payment_method_id)',
        'Only one fee rule is allowed per company, website and payment method.',
    )

    @api.model
    def _scope_error_message(self):
        return self.env._('Only one fee rule is allowed per company, website and payment method.')

    @api.model
    def _extract_scope_values(self, vals, record=None):
        company_id = vals.get('company_id')
        payment_method_id = vals.get('payment_method_id')
        website_id = vals.get('website_id')

        if record:
            if company_id is None:
                company_id = record.company_id.id
            if payment_method_id is None:
                payment_method_id = record.payment_method_id.id
            if website_id is None:
                website_id = record.website_id.id or False
        else:
            if company_id is None:
                company_id = self.env.company.id
            if website_id is None:
                website_id = False

        return company_id, website_id or False, payment_method_id

    @api.model
    def _validate_unique_scope_values(self, company_id, website_id, payment_method_id, exclude_id=False):
        if not payment_method_id:
            return
        domain = [
            ('company_id', '=', company_id),
            ('website_id', '=', website_id),
            ('payment_method_id', '=', payment_method_id),
        ]
        if exclude_id:
            domain.append(('id', '!=', exclude_id))
        duplicate = self.with_context(active_test=False).search(domain, limit=1)
        if duplicate:
            raise ValidationError(self._scope_error_message())

    @api.model_create_multi
    def create(self, vals_list):
        seen_scopes = set()
        for vals in vals_list:
            company_id, website_id, payment_method_id = self._extract_scope_values(vals)
            scope = (company_id, website_id, payment_method_id)
            if scope in seen_scopes:
                raise ValidationError(self._scope_error_message())
            seen_scopes.add(scope)
            self._validate_unique_scope_values(company_id, website_id, payment_method_id)
        return super().create(vals_list)

    def write(self, vals):
        for rule in self:
            company_id, website_id, payment_method_id = self._extract_scope_values(vals, record=rule)
            self._validate_unique_scope_values(
                company_id,
                website_id,
                payment_method_id,
                exclude_id=rule.id,
            )
        return super().write(vals)

    @api.constrains('fee_percent')
    def _check_fee_percent(self):
        for rule in self:
            if rule.fee_percent < 0.0 or rule.fee_percent > 1.0:
                raise ValidationError(self.env._('The fee percentage must be between 0% and 100%.'))

    @api.constrains('company_id', 'website_id', 'payment_method_id')
    def _check_unique_scope(self):
        for rule in self:
            self._validate_unique_scope_values(
                rule.company_id.id,
                rule.website_id.id or False,
                rule.payment_method_id.id,
                exclude_id=rule.id,
            )
