# Walkthrough prep (interview defence)

**Why dedup on ID, not exact rows?** Exact rows find only 1,133. Raw city aliases and equivalent UTC/IST timestamps make many copies look different. Normalize first, assert duplicate-ID equivalence, retain one per ID. The total removed is 3,702. Never merge a refund event with its parent during deduplication; refund IDs have -R.

**Why does timezone matter?** A UTC timestamp of 2026-09-27 18:30Z is 2026-09-28 00:00 IST: both night and post-launch. Treating UTC as local shifts the launch and night boundaries. Convert only legacy_pos, not the already-local app strings.

**How was refund handled?** Preserve negative refund rows until after dedup/test exclusion, strip -R to find the original order; store positive refund magnitude on the delivered record. The parent placed time determines the city/period/hour. Never count refunds as new orders.

**Why is margin negative when revenue exceeds riders?** Night goods-margin revenue + fees beats rider and packaging costs; INR 2,300 per enabled store every night is a fixed capacity cost. Full calendar: 16 × 56 = 896; total INR 2,060,800. Average night cost is INR 70.23/order. After allocating fixed store cost, night CM is INR -21.52/order vs day INR 97.17.

**What if a store-night receives no orders?** Its cost still accrues; build a complete calendar, allocate active costs locally, then empty-night cost to the city-week night orders. Zero empty nights in this data. Fail loudly if an entire city-week has no orders, because a zero-order city-week needs separate ledger reporting.

**Why not subtract the refund directly in primary margin?** The provided formula is 22% × (GMV - discount) + fee. Q2 and Q9 explicitly subtract/refund GMV; primary margin adheres to cost sheet. Refund-adjusted sensitivity subtracts 22% of refunded GMV and is more negative. Real inventory write-off/fee reimbursement may differ.

**Is 85.72% repeat caused by the launch?** No. This is conditional on at least one night order, so it is descriptive. A comparison to nonnight users is self-selected. The randomized experiment tests the subsidy and not the launch itself.

**Why all 42,000 assigned users?** ITT protects randomization. Excluding zeros selects on post-treatment behaviour, distorts conversion and frequency. Free 21,098 vs control 20,902. Orders/user 0.74671 vs 0.65013. Lift 14.85%.

**Could the experiment result be wrong?** SRM p 0.341 and city p 0.492 do not prove perfect balance. Pre-active rate and tenure differ; adjusted frequency remains approximately +0.097/user. User-level robust inference avoids order-level pseudoreplication. Spillovers/interference, short time, nonstationary novelty and exploratory multiple comparisons remain risks.

**What's the experiment's decision?** More frequency, no statistically conclusive conversion/AOV uplift, and lower variable CM/user. The treatment changed realized delivery fee from INR 25 to INR 0. The week-16 frequency difference is near zero; late-minus-early contrast is negative. Test a capped free-delivery threshold rather than scale blanket subsidy.

**Why not infer higher fees fix it?** Scenario assumes unchanged demand/mix and fixed cost. Fee elasticity is unknown. Randomize a revised offer, monitor incremental variable CM per assigned user, fully allocated CM/order, refund and SLA guardrails.

**What is the bonus forecast?** Eight weeks of night volumes; rolling-origin comparison of 3 simple models, 5 one-step folds. Damped trend has best MAE. Ranges are heuristic, not calibrated. Four weeks forecast ~3512, 3489, 3468, 3448 orders.

**Dashboard drill-down demo:** choose Night → Hyderabad, show negative margin and refund/on-time/repeat. Click Unit Economics to explain the cost bridge. Experiment tab shows fixed ITT readout. Scenario tab varies revenue or volume. Audit tab has all 12 answers/queries.

**Note:** The user should run and understand the project before submitting; do not present AI-assisted choices as unaided work.
