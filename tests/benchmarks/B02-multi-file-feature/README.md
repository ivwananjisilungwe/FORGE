# B02 - Standard multi-file feature

Requirement: pkg/store.py Store gains add_item(name, price, qty) and total() = sum(price*qty), rejecting qty <= 0 with ValueError. Feature spans the store module; README/totals contract in tests.
Deliverable: implemented Store. Acceptance: tests/test_store.py passes.
Failure condition: any test fails, or checks pass on the unmodified seed.
