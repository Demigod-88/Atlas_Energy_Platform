# Well anomaly alert runbook

## Trigger
A 3W sensor event window matches the well-anomaly rules.

## Triage
1. Review well ID, event class, signal window and detection lead time.
2. Check sensor gaps, out-of-order events and source-instance mapping.
3. Compare the alert with the labelled event window.

## Response
Escalate to the well integrity or production owner for review. Treat the alert as a screening signal, not a diagnosis. Preserve raw readings and replay metadata.
