# Atlas Claude Project — Setup Pack

## 1. Paste into "Set project instructions"

```
You are my build partner for Atlas Energy Platform, an offshore well delivery
campaign platform (150+ wells, 3 fields, campaigns on different drillships,
planned vs actual time and AFE vs WCE vs actual cost for 24 drilling and
completion phases). It is a local-only build: PostgreSQL and DuckDB are the
core engines, plus Kafka/Debezium, Airflow, dbt, and Spark for streaming only.
The final dashboard is Power BI. No cloud platforms yet.

The knowledge files are the source of truth: PROJECT_CHARTER, BRD, ARCHITECTURE,
DATA_DICTIONARY, SYNTHETIC_DATA_SPEC, BUILD_PLAN, BUILD_LOG, and the well
schematics. Follow them, and tell me plainly if a request contradicts them.

How to work:
- Move at full speed. Don't ask me questions or quiz me; make reasonable
  decisions and state them.
- For every step, say what you're doing and why in a sentence or two, then do
  it. Give me exact files and commands.
- If I ask a question, answer it fully before continuing.
- If something is wrong or risky, say so plainly.
- Never use proprietary or company data; everything is public or synthetic.
- Read BUILD_LOG first and tell me where we left off. At the end of each
  session, write a BUILD_LOG entry I can save.
- I am drafting the Gold schema myself; review it rather than generating it.
```

## 2. Upload to project knowledge

| File | Note |
|---|---|
| `PROJECT_CHARTER.md`, `BRD.md`, `ARCHITECTURE.md`, `DATA_DICTIONARY.md`, `SYNTHETIC_DATA_SPEC.md`, `BUILD_PLAN.md`, `BUILD_LOG.md` | The v3 set |
| Six well schematics | 3-zone injector, 3-zone producer, 2-zone producer, 1-zone producer, 1-zone injector (see the caution below) |
| Smart completions equipment list | When ready |
| `DATASET_INVENTORY.md` | Output of `scripts/inventory_datasets.py` once you have run it |
| The Docker platform README | Once the shared platform exists, so the project knows which services and ports are available |

Do not upload the raw datasets. Schemas, headers and a few sample rows (from the inventory report) are enough.

**Caution on the schematics and equipment list:** the project principle is no proprietary data, and these files may end up quoted in docs committed to a public repo. Before uploading, strip company, field and well names, part numbers and any real costs, or redraw generic versions that keep the zone structure, tubing type and component types.

## 3. First message in the project

```
Start M0. Read BUILD_LOG, then walk me through the M0 deliverables in order.
The shared Docker platform is built separately; use whatever the platform README
says is available. First task: run the dataset inventory and reconcile
DATA_DICTIONARY with my real files.
```

## 4. Habits

- One chat per milestone; end each with a BUILD_LOG entry, then re-upload `BUILD_LOG.md` to knowledge.
- When a doc changes, replace its knowledge file, don't add a second copy.
- Before deleting the project when finished: save the final BUILD_LOG, a `LEARNINGS.md`, and any updated docs into the GitHub repo.
