# Atlas evidence index

Evidence for milestones M1 through M6. The packs separate saved outputs, repeatable verification, historical results, and genuine application or live-endpoint captures. Derived crops and generated endpoint views are labelled as such.

| Milestone | Evidence location | Photo coverage | Notes |
| --- | --- | --- | --- |
| M1 | [m1/](m1/README.md) | One verified desktop evidence-view screenshot | Bronze inventory and source checks; historical ingestion/idempotency results remain labelled. |
| M2 | [m2/](m2/README.md) | One verified desktop evidence-view screenshot | Fresh dbt Silver and Gold test rerun plus historical deterministic rebuild evidence. |
| M3 | [m3/](m3/README.md) | Original Power BI model screenshot, enlarged crop, and three derived detail crops | Crops improve inspection only; they are not new Power BI captures. PBIX and refresh qualification remain documented. |
| M4 | [m4/](m4/README.md) | Connector-list browser capture plus live connector/task status endpoint capture | Connector and task both RUNNING on 2026-12-29. Replay results remain historical. |
| M5 | [m5/](m5/README.md) | Airflow home screenshot plus live component-health endpoint capture | Airflow API health confirms MetaDatabase, Scheduler and DAG Processor healthy; Triggerer is unconfigured (null), not a failed service. |
| M6 | [m6/](m6/README.md) | PBIP project, model inventory and Gold CSV samples | Report screenshots and the PDF export come from the final PBIP. |

## Evidence rules

- Historical results are labelled with their original session date.
- Fresh verification is labelled with its actual run date and local/UTC basis where available.
- No simulated incident is described as a real upstream outage.
- Derived crops are never described as fresh application captures.
- The model view, Kafka connector list and Airflow home captures are cropped to remove desktop and browser chrome.
- Generated endpoint views state the live endpoint and capture timestamp.
- No missing screenshot, log, or runtime result is fabricated.
- The local filesystem lake is the implemented target; the originally planned MinIO target was not used.
