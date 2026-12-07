# B12 - Integrated realistic engineering slice

Requirement: fix app/store.py: subtotal = sum(price*qty); over 100 applies ONE 10% discount; then 5% tax on the discounted subtotal. format_receipt prints item lines, Subtotal, Tax (5%), Total. Seed double-discounts and omits the tax line.
Acceptance: tests/test_store.py passes.
