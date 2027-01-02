# Atlas Energy Power BI report

| File | Purpose |
|---|---|
| `Atlas Energy.pbip` | Source of truth: open this in Power BI Desktop |
| `Atlas Energy.SemanticModel/` | Model definition in TMDL |
| `Atlas Energy.Report/` | Report definition |
| `exports/Atlas_Energy_Report.pdf` | PDF export of all 13 pages |
| `Atlas Energy.pbix` | Legacy snapshot, not kept current |

## Semantic model

Import mode over PostgreSQL `atlas`: 35 tables, 40 measures, 57 relationships. Single-user, with no row-level security.

- The warehouse supplies 14 dimensions and 15 facts from the `gold` schema.
- The model adds `dim_drillship_rate` (rig rate history), four observability tables from the `obs` schema, and `_Measures`.
- Relationships are single-direction, one-to-many from dimensions to facts. Role-playing dates use inactive relationships.
- Measures are defined in [`_Measures.tmdl`](Atlas%20Energy.SemanticModel/definition/tables/_Measures.tmdl).

## Refresh

1. Start PostgreSQL and build the warehouse (see the [root README](../README.md)).
2. Open `Atlas Energy.pbip`, enter database credentials when prompted, and click **Refresh**.

The server `localhost:5432` and database `atlas` are written into each table query. To use another server, change the data source in **Transform data > Data source settings**.

`fact_well_event` has about 1.9 million rows and takes the longest to load.
