# B06 - Refactor with unchanged public API

Requirement: app/price.py total(items) keeps its signature and behaviour, but money rounding must be half-up to cents via Decimal (unit prices are floats; convert via str()). Seed rounds with float round() and fails half-up edges.
Deliverable: refactored app/price.py. Acceptance: tests/test_price.py passes.
