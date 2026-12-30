# M2 deterministic rebuild evidence

**Historical run:** 2026-12-06, Build Log Session 6.

The `scripts.verify_silver_rebuild` workflow compared each of the 37 Silver models before and after a complete rebuild. It compared both row counts and row-value hashes.

**Recorded result:** all 37 models reproduced with matching row counts and row-value hashes.

The build log also records the issue found in an earlier attempt: floating-point variation in event-window averages. Numeric precision was bounded and outputs rounded to one decimal, which made the repeated build deterministic.

The verification is a historical result. The rebuild is not rerun in this evidence pass because it rewrites the Silver lake outputs.
