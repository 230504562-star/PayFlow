# ADR 0006 — Represent Money as Integer Minor Units

**Status:** Accepted  **Date:** 2026-12-13

## Context
Floating-point numbers cannot represent most decimal amounts exactly
(`0.1 + 0.2 != 0.3`). In payments, even one cent of error is unacceptable.

## Decision
Create an immutable `Money` value object holding `amount_minor` (int, e.g. cents) and
`currency`. Input strings are parsed with `Decimal`; more than 2 decimals is rejected.
Fees use `Decimal` percentages with ROUND_HALF_UP. Adding or comparing different
currencies raises an error. Supported currencies: USD, EUR, TRY.

## Alternatives considered
* **float** — rounding errors.
* **Decimal everywhere** — correct, but integers are simpler to store and compare.

## Consequences
* (+) Exact arithmetic; currency mismatches are caught.
* (−) Must convert for display (`to_decimal_str`). Currencies with 0 or 3 decimals
  (JPY, KWD) would need a per-currency exponent — out of scope.
