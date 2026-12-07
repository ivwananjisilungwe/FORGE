# B04 - Debugging and failure recovery

Requirement: app/pricing.py apply_discount(price, pct) returns price reduced by pct percent, and load_prices(path) returns {} for a malformed/missing prices file instead of raising (recovery behaviour). Seed adds instead of subtracting and raises on malformed JSON.
Deliverable: root-cause fix + recovery handling. Acceptance: tests/test_pricing.py passes including the malformed-file case.
Failure condition: any test fails, or the discount bug is masked (e.g. tests edited) - harness invalid if seed passes.
