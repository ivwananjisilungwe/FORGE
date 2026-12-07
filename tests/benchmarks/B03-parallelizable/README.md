# B03 - Independent parallelizable work

Requirement: three independent modules - mods/a.py slugify(text), mods/b.py clamp(value, lo, hi), mods/c.py parse_tag(text) - each per its tests. No shared state; suitable for concurrent delegation with disjoint ownership.
Deliverable: all three modules implemented. Acceptance: tests/test_mods.py passes.
Failure condition: any module test fails, or checks pass on the seed.
