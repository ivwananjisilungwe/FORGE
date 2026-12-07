# B07 - API/service validation

Requirement: app/validate.py validate_age enforces integer age in 0..150 and parse_amount enforces finite non-negative numeric text; every violation raises ValueError. Seed accepts out-of-range ages and non-finite amounts.
Deliverable: hardened app/validate.py. Acceptance: tests/test_validate.py passes.
