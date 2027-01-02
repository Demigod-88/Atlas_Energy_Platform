# Gold sample outputs

These small CSV extracts were generated from the local Atlas PostgreSQL gold schema on 2027-01-02. They contain fictional/synthetic Atlas business entities and model outputs, not employer data or raw third-party source files.

| File | Grain | Rows |
|---|---|---:|
| gold_dim_field_sample.csv | Field dimension | 3 |
| gold_dim_campaign_sample.csv | Campaign dimension | 10 |
| gold_fact_phase_performance_sample.csv | Well and phase performance | 20 |
| gold_fact_phase_cost_line_sample.csv | Well, phase and cost category | 20 |

The extracts are illustrative samples only. They are not complete datasets and must not be used to reproduce portfolio totals. Amounts are USD; hours and rate units follow the Gold model definitions in docs/DATA_DICTIONARY.md. Regenerate after a Gold rebuild if the sample data changes.
