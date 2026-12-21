# ADR 0005 — Tokenization and PCI DSS Basics

**Status:** Accepted  **Date:** 2026-12-13

## Context
PCI DSS forbids storing sensitive authentication data (CVV) after authorization and
requires the card number (PAN) to be protected wherever it is stored. Storing PANs
would put the whole system in PCI scope and create a major data-breach risk. We still
need to show a user's history per card.

## Decision
* Never store, log or return the PAN or CVV.
* Store only `CardInfo`: token, brand, last 4 digits, expiry.
* `TokenVault.tokenize(pan)` = `"tok_" + HMAC-SHA256(secret_key, pan)[:16]`. It is
  one-way, and the same card always gives the same token, so history can be searched by token.
* The secret key is kept in `data/vault.key` (excluded from git).
* The API never logs request bodies and hides internal error details.

## Alternatives considered
* **Encrypting the PAN** — reversible, so the key becomes a high-value target; we never
  need the PAN back.
* **Random tokens with a lookup table** — the table would still need protecting; HMAC
  gives the same benefit without it.

## Consequences
* (+) A database leak exposes no usable card data (tested: JSON file contains no PAN/CVV).
* (+) History by card still works.
* (−) Refunds go to the original transaction (not to a new card number), which is how
  real gateways work anyway.
* Note: a production system would use a certified vault/HSM, key rotation and TLS.
