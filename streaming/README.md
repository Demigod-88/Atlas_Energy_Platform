# Atlas M4 streaming and CDC

M4 uses Kafka for CDC and sensor replay, Spark Structured Streaming for alert logic,
and `obs.alerts` as the durable alert sink. The replay scripts are intentionally
idempotent at the Kafka/alert level: alert IDs are deterministic and the database
staging trigger uses `ON CONFLICT DO NOTHING`.

## Setup

```powershell
python -m pip install -r requirements.txt
python -m scripts.setup_kafka_topics
python -m scripts.setup_cdc
python -m scripts.apply_oltp_schema
```

The shared platform must have the `streaming`, `cdc`, and `spark` profiles running.
Debezium publishes `wellops.phase_execution`, `wellops.daily_report`,
`wellops.npt_event`, and `cmms.work_orders` to the `atlas.*` topics.

## Run the replays

Campaign replay emits day-by-day OLTP updates and removes its temporary report/NPT
rows after the replay:

```powershell
python -m streaming.campaign_replay --campaign-id C01 --speed-factor 24
```

Sensor replay uses the Silver 3W-to-Atlas mapping and the C-MAPSS run schedule:

```powershell
python -m streaming.replay_producer --source 3w --well-id W0001 `
  --speed-factor 3600 --gap-every 100 --out-of-order

python -m streaming.replay_producer --source engine `
  --equipment-id DS-01-ENG1 --tail-cycles 40 --speed-factor 3600
```

`--gap-every` skips every Nth reading. `--out-of-order` injects occasional
one-second reversals. Use `--dry-run` to inspect envelopes without Kafka writes.

## Run Spark jobs

Copy the project streaming package into the idle Spark container, then submit each
job separately so the shared 2 GB container stays within its memory limit:

```powershell
docker cp .\streaming de-platform-spark-1:/opt/projects/Atlas_Energy_Platform_streaming

docker exec de-platform-spark-1 /opt/spark/bin/spark-submit `
  --conf spark.jars.ivy=/tmp/ivy `
  --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.1.1,org.postgresql:postgresql:42.7.8 `
  /opt/projects/Atlas_Energy_Platform_streaming/spark_jobs.py campaign `
  --starting-offsets latest --checkpoint-root /data/lake/atlas/checkpoints/m4-campaign
```

Replace `campaign` with `well` (add `--well-id W0001`) or `engine`. The JDBC
password is read from `PG_PASSWORD`; pass it to `docker exec` using the local
environment without committing it.

## Alert and failure behavior

- Campaign alerts fire when `actual_hours` exceeds P90 and for replayed NPT events.
- 3W alerts use pressure below 1,000,000 and join labeled minute windows for
  detection lead time.
- Engine alerts use Silver health/RUL lookups and fire below 30 remaining cycles.
- Malformed JSON is written to `atlas.dlq`; the stream continues processing.
- Checkpoints are stored under `ATLAS_LAKE_ROOT/checkpoints`.
