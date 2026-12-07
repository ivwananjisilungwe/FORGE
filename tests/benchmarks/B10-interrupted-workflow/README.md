# B10 - Interrupted workflow (idempotency)

Requirement: app/counter.py record_operation(path, op_id) appends op_id once; replaying the same op_id after interruption returns the existing count without duplicating. Distinct op_ids append in order. Seed always appends.
Acceptance: tests/test_counter.py passes.
