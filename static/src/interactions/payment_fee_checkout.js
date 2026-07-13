import { _t } from '@web/core/l10n/translation';
import { rpc } from '@web/core/network/rpc';
import { patch } from '@web/core/utils/patch';

import { PaymentForm } from '@payment/interactions/payment_form';

patch(PaymentForm.prototype, {

    _jcaIsWebsiteCheckoutPaymentFlow() {
        const route = this.paymentContext['transactionRoute'] || '';
        return route.startsWith('/shop/payment/transaction/');
    },

    _jcaUpdateCheckoutSummary(summaryValues) {
        const containers = document.querySelectorAll('#o_cart_summary_offcanvas, div.o_total_card');
        containers.forEach(container => {
            const amountUntaxed = container.querySelector(
                'tr[name="o_order_total_untaxed"] .monetary_field'
            );
            const amountTax = container.querySelector('tr[name="o_order_total_taxes"] .monetary_field');
            const amountTotal = container.parentElement?.querySelectorAll(
                'tr[name="o_order_total"] .monetary_field, #amount_total_summary.monetary_field'
            );
            if (amountUntaxed && summaryValues.amount_untaxed) {
                amountUntaxed.innerHTML = summaryValues.amount_untaxed;
            }
            if (amountTax && summaryValues.amount_tax) {
                amountTax.innerHTML = summaryValues.amount_tax;
            }
            if (amountTotal && summaryValues.amount_total) {
                amountTotal.forEach(el => {
                    el.innerHTML = summaryValues.amount_total;
                });
            }
        });
    },

    async _jcaSyncPaymentMethodFee() {
        if (!this._jcaIsWebsiteCheckoutPaymentFlow()) {
            return;
        }
        const checkedRadio = this.el.querySelector('input[name="o_payment_radio"]:checked');
        if (!checkedRadio) {
            return;
        }

        const paymentMethodId = this._getPaymentOptionType(checkedRadio) === 'payment_method'
            ? this._getPaymentOptionId(checkedRadio)
            : null;

        try {
            const summaryValues = await this.waitFor(rpc('/shop/set_payment_method_fee', {
                payment_method_id: paymentMethodId,
            }));
            this._jcaUpdateCheckoutSummary(summaryValues || {});
        } catch {
            this._displayErrorDialog(
                _t('Payment processing failed'),
                _t('The cart has been updated. Please refresh the page.'),
            );
        }
    },

    async selectPaymentOption(ev) {
        await super.selectPaymentOption(...arguments);
        await this._jcaSyncPaymentMethodFee();
    },

});
