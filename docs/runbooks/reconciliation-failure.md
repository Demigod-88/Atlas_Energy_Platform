# Reconciliation failure runbook

## Trigger
An M5 cross-layer or invariant check writes `fail` to `obs.dq_results`.

## Triage
1. Identify the failed check, observed value and threshold.
2. Compare the source tables and Gold models named by the check.
3. Check the most recent successful Bronze, Silver and Gold runs.
4. Determine whether the cause is missing input, duplicate input, transformation logic or an incomplete rebuild.

## Recovery
Repair the source or transformation. Re-run the affected layer from its supported entry point. Run the full reconciliation again. Do not edit Gold facts manually.
