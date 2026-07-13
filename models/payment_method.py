from odoo import fields, models


class PaymentMethod(models.Model):
    _inherit = 'payment.method'

    payment_fee_rule_ids = fields.One2many('jca.payment.method.fee.rule', 'payment_method_id')
