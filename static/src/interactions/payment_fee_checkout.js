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
        this._jcaUpdateCartSummaryLines(summaryValues);
        this._jcaUpdateFeeInfoMessage(summaryValues);
    },

    _jcaUpdateCartSummaryLines(summaryValues) {
        if (!summaryValues.cart_summary_html) {
            return;
        }
        const html = summaryValues.cart_summary_html;
        // Replace cart summary contents in both desktop card and mobile offcanvas.
        const desktop = document.querySelector('div.o_total_card .card-body .d-none.d-lg-block');
        if (desktop) {
            // Preserve totals block (rendered by website_sale.total template) which is a sibling of
            // the cart_summary_content block. Only replace the first div (cart summary content).
            const firstDiv = desktop.querySelector(':scope > div');
            if (firstDiv) {
                firstDiv.outerHTML = html;
            }
        }
        const offcanvasBody = document.querySelector('#o_cart_summary_offcanvas .offcanvas-body');
        if (offcanvasBody) {
            offcanvasBody.innerHTML = html;
        }
    },

    _jcaUpdateFeeInfoMessage(summaryValues) {
        const paymentContainer = document.querySelector('#payment_method');
        if (!paymentContainer) {
            return;
        }
        let alertEl = paymentContainer.querySelector('.o_jca_payment_fee_info');
        const feeInfo = summaryValues.fee_info || {};
        if (feeInfo.has_fee && feeInfo.message) {
            if (!alertEl) {
                alertEl = document.createElement('div');
                alertEl.className = 'o_jca_payment_fee_info alert alert-info mt-2 mb-2';
                alertEl.setAttribute('role', 'alert');
                paymentContainer.prepend(alertEl);
            }
            alertEl.innerHTML = feeInfo.message;
        } else if (alertEl) {
            alertEl.remove();
        }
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
