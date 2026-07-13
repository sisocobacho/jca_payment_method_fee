# JCA Payment Method Fee

Adds payment-method based checkout fees for Odoo 19 website sales.

## Behavior

- Configure fee rules per payment method.
- Fee is computed as a percentage of the order total including taxes.
- Fee is materialized as a dedicated sale order line using the configurable fee product.
- Fee is recalculated when checkout payment method changes and before transaction processing.

## Notes

- Scope is website checkout and sale orders (POS not included).
