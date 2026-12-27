# AI use and verification

AI helped to profile the raw data, implement the reproducible pandas pipeline, generate SQL cross-checks, design the dashboard and prepare the report. The author should review and run the pipeline before submission and be ready to explain all choices.

**Observed correction:** AI initially used exact-row duplication as a candidate estimate (1,133 duplicates). Grouping by order ID identified 3,702 repeated IDs: 1,794 duplicate-ID groups varied in raw city string, and 1,547 varied in source system/time format. After canonical city and IST conversion, all duplicates agree on business values; ID-level deduplication removes the full 3,702 rows. This directly changes the denominator.

**Verification:** inspect source README/cost sheet, assert canonical equivalence, reconcile delivered IDs/refunds and calendar cost, compare all 12 answer outputs using independent SQLite queries, test ITT denominators, examine pre-randomization covariates, and perform HC3 adjustment. No numbers are invented by the assistant.

**Honest limitations:** fixed costs allocated to arms are not causal; observed repeat is not incremental retention; short forecast and approximate ranges; no calibrated fee elasticity or LTV. The ask-data panel is a deterministic query router, not an LLM.
