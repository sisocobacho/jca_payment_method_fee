def post_init_hook(cr, registry):
    del registry
    cr.execute(
        """
        UPDATE jca_payment_method_fee_rule
           SET fee_percent = fee_percent / 100.0
         WHERE fee_percent > 1.0
           AND fee_percent <= 100.0
        """
    )
