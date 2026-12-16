"""Spark Structured Streaming jobs for Atlas M4 alerts."""

from __future__ import annotations

import argparse
import os
from pathlib import Path


def _spark():
    from pyspark.sql import SparkSession

    return (
        SparkSession.builder.appName("atlas-m4-streaming")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )


def _jdbc_url() -> str:
    host = os.getenv("PG_DOCKER_HOST", "host.docker.internal")
    port = os.getenv("PG_DOCKER_PORT", "5432")
    database = os.getenv("ATLAS_DB", "atlas")
    return f"jdbc:postgresql://{host}:{port}/{database}"


def _jdbc_properties() -> dict:
    return {
        "user": os.getenv("PG_USER", "de_user"),
        "password": os.getenv("PG_PASSWORD", ""),
        "driver": "org.postgresql.Driver",
    }


def _read_kafka(spark, topics: str, starting_offsets: str):
    bootstrap = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
    return (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", bootstrap)
        .option("subscribe", topics)
        .option("startingOffsets", starting_offsets)
        .option("failOnDataLoss", "false")
        .load()
    )


def _write_alerts(batch, epoch_id):
    if batch.rdd.isEmpty():
        return
    (
        batch.write.format("jdbc")
        .option("url", _jdbc_url())
        .option("dbtable", "obs.alert_staging")
        .option("batchsize", "100")
        .options(**_jdbc_properties())
        .mode("append")
        .save()
    )


def _write_dlq(batch, epoch_id):
    if batch.rdd.isEmpty():
        return
    (
        batch.select("key", "value")
        .write.format("kafka")
        .option("kafka.bootstrap.servers", os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"))
        .option("topic", "atlas.dlq")
        .save()
    )


def _checkpoint(job: str, checkpoint_root: str) -> str:
    path = Path(checkpoint_root) / job
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def _dlq_frame(raw, invalid_reason, raw_column="value"):
    from pyspark.sql import functions as F

    return (
        raw.filter(invalid_reason)
        .select(
            F.concat_ws(
                ":",
                F.col("topic"),
                F.col("partition").cast("string"),
                F.col("offset").cast("string"),
            ).alias("key"),
            F.to_json(
                F.struct(
                    F.col("topic"),
                    F.col("partition"),
                    F.col("offset"),
                    F.col(raw_column).cast("string").alias("raw_value"),
                    F.current_timestamp().alias("detected_ts"),
                    F.lit("invalid_json_or_envelope").alias("error"),
                )
            ).alias("value"),
        )
    )


def campaign_job(spark, checkpoint_root: str, starting_offsets: str):
    from pyspark.sql import functions as F

    raw = _read_kafka(
        spark,
        "atlas.wellops.phase_execution,atlas.wellops.npt_event",
        starting_offsets,
    )
    after = F.get_json_object(F.col("value").cast("string"), "$.after")
    operation = F.get_json_object(F.col("value").cast("string"), "$.op")
    invalid = (
        after.isNull()
        & (operation.isNull() | (operation != "d"))
        & (F.col("topic") == "atlas.wellops.phase_execution")
    ) | (
        after.isNull()
        & (operation.isNull() | (operation != "d"))
        & (F.col("topic") == "atlas.wellops.npt_event")
    )
    value = F.col("value").cast("string")
    phases = (
        raw.filter(F.col("topic") == "atlas.wellops.phase_execution")
        .select(
            F.get_json_object(value, "$.after.phase_execution_id").alias("phase_execution_id"),
            F.get_json_object(value, "$.after.well_id").alias("well_id"),
            F.get_json_object(value, "$.after.phase_code").alias("phase_code"),
            F.get_json_object(value, "$.after.status").alias("status"),
            F.get_json_object(value, "$.after.actual_hours").cast("decimal(12,2)").alias("actual_hours"),
            F.get_json_object(value, "$.after.last_updated_ts").cast("long").alias("last_updated_ts"),
        )
        .filter(F.col("status") == "in_progress")
    )
    plans = (
        spark.read.format("jdbc")
        .option("url", _jdbc_url())
        .option(
            "dbtable",
            "(select well_id, phase_code, planned_hours_p90 "
            "from wellops.well_phase_plan where plan_version=1) p",
        )
        .options(**_jdbc_properties())
        .load()
    )
    phase_alerts = (
        phases.join(plans, ["well_id", "phase_code"], "inner")
        .filter(F.col("actual_hours") > F.col("planned_hours_p90"))
        .select(
            F.concat(
                F.lit("campaign-p90:"),
                F.col("phase_execution_id"),
                F.lit(":"),
                F.col("planned_hours_p90"),
            ).alias("alert_id"),
            F.lit("campaign_phase_p90").alias("alert_type"),
            F.col("well_id").alias("entity_id"),
            F.when(
                F.col("actual_hours") - F.col("planned_hours_p90")
                >= F.col("planned_hours_p90") * F.lit(0.25),
                F.lit("critical"),
            )
            .otherwise(F.lit("warning"))
            .alias("severity"),
            F.timestamp_micros(F.col("last_updated_ts")).alias("event_ts"),
            F.current_timestamp().alias("detected_ts"),
            F.to_json(
                F.struct(
                    F.col("phase_execution_id"),
                    F.col("phase_code"),
                    F.col("actual_hours"),
                    F.col("planned_hours_p90"),
                    (
                        F.col("actual_hours") - F.col("planned_hours_p90")
                    ).alias("overrun_hours"),
                )
            ).cast("string")
            .alias("details"),
        )
    )
    npt = (
        raw.filter(F.col("topic") == "atlas.wellops.npt_event")
        .select(
            F.get_json_object(value, "$.after.npt_id").alias("npt_id"),
            F.get_json_object(value, "$.after.well_id").alias("well_id"),
            F.get_json_object(value, "$.after.phase_code").alias("phase_code"),
            F.get_json_object(value, "$.after.start_ts").cast("long").alias("start_ts"),
            F.get_json_object(value, "$.after.hours").cast("decimal(12,2)").alias("hours"),
            F.get_json_object(value, "$.after.cause_category").alias("cause_category"),
        )
        .filter(F.col("npt_id").isNotNull())
    )
    npt_alerts = npt.select(
        F.concat(F.lit("npt:"), F.col("npt_id")).alias("alert_id"),
        F.lit("campaign_npt").alias("alert_type"),
        F.col("well_id").alias("entity_id"),
        F.when(F.col("hours") >= F.lit(24), F.lit("critical"))
        .otherwise(F.lit("warning"))
        .alias("severity"),
        F.timestamp_micros(F.col("start_ts")).alias("event_ts"),
        F.current_timestamp().alias("detected_ts"),
        F.to_json(
            F.struct(
                F.col("npt_id"),
                F.col("phase_code"),
                F.col("hours"),
                F.col("cause_category"),
            )
        )
        .cast("string")
        .alias("details"),
    )
    alerts = phase_alerts.unionByName(npt_alerts).dropDuplicates(["alert_id"])
    dlq = _dlq_frame(raw, invalid)

    def sink(batch, epoch_id):
        _write_alerts(batch.select(*alerts.columns), epoch_id)

    query = alerts.writeStream.foreachBatch(sink).option(
        "checkpointLocation", _checkpoint("campaign", checkpoint_root)
    ).start()
    dlq.writeStream.foreachBatch(_write_dlq).option(
        "checkpointLocation", _checkpoint("campaign-dlq", checkpoint_root)
    ).start()
    query.awaitTermination()


def well_job(spark, checkpoint_root: str, starting_offsets: str, well_id: str | None):
    from pyspark.sql import functions as F
    from pyspark.sql.types import (
        DoubleType,
        StringType,
        StructField,
        StructType,
    )

    raw = _read_kafka(spark, "atlas.scada.well_sensors", starting_offsets)
    envelope_schema = StructType(
        [
            StructField("event_id", StringType()),
            StructField("source_ts", StringType()),
            StructField("entity_id", StringType()),
            StructField("payload", StringType()),
        ]
    )
    parsed = raw.select(
        F.col("topic"),
        F.col("partition"),
        F.col("offset"),
        F.col("value").cast("string").alias("raw_value"),
        F.from_json(F.col("value").cast("string"), envelope_schema).alias("event"),
    )
    invalid = (
        F.col("event.event_id").isNull()
        | F.col("event.payload").isNull()
    )
    sensor_schema = StructType(
        [
            StructField("source_instance", StringType()),
            StructField("P-PDG", DoubleType()),
            StructField("T-TPT", DoubleType()),
            StructField("class", StringType()),
            StructField("state", StringType()),
        ]
    )
    sensors = (
        parsed.filter(~invalid)
        .select(
            F.col("event.event_id").alias("event_id"),
            F.to_timestamp(F.col("event.source_ts")).alias("source_ts"),
            F.col("event.entity_id").alias("well_id"),
            F.from_json(F.col("event.payload"), sensor_schema).alias("payload"),
        )
        .select("event_id", "source_ts", "well_id", "payload.*")
        .filter(F.col("`P-PDG`") < F.lit(1_000_000))
    )
    if well_id:
        sensors = sensors.filter(F.col("well_id") == well_id)

    windows = (
        spark.read.parquet("/data/lake/atlas/silver/intermediate/well_sensor_event_windows.parquet")
        .filter(F.col("has_event_label"))
    )
    if well_id:
        windows = windows.filter(F.col("well_id") == well_id)
    windows = windows.select(
        F.col("well_id"),
        F.col("source_instance"),
        F.col("event_minute_utc"),
        F.md5(
            F.concat_ws(
                "|",
                F.col("well_id"),
                F.col("source_instance"),
                F.concat(
                    F.col("event_minute_utc").cast("string"),
                    F.lit("+00"),
                ),
            )
        ).alias("well_event_key"),
    ).withColumn(
        "window_end_ts",
        F.col("event_minute_utc") + F.expr("interval 1 minute"),
    )
    windows = F.broadcast(windows)
    alerts = (
        sensors.withColumn("event_minute_utc", F.date_trunc("minute", F.col("source_ts")))
        .join(windows, ["well_id", "source_instance", "event_minute_utc"], "left")
        .select(
            F.concat(
                F.lit("well-anomaly:"),
                F.col("well_id"),
                F.lit(":"),
                F.col("source_ts"),
            ).alias("alert_id"),
            F.lit("well_anomaly").alias("alert_type"),
            F.col("well_id").alias("entity_id"),
            F.lit("warning").alias("severity"),
            F.col("source_ts").alias("event_ts"),
            F.current_timestamp().alias("detected_ts"),
            F.to_json(
                F.struct(
                    F.col("event_id").alias("source_event_id"),
                    F.col("source_instance"),
                    F.col("`P-PDG`").alias("downhole_pressure"),
                    F.col("`T-TPT`").alias("tubing_temperature"),
                    F.col("well_event_key"),
                    (
                        (F.unix_timestamp(F.col("window_end_ts"))
                         - F.unix_timestamp(F.col("source_ts"))) / F.lit(60)
                    ).alias("detection_lead_time_minutes"),
                )
            ).cast("string").alias("details"),
        )
        .dropDuplicates(["alert_id"])
    )
    dlq = _dlq_frame(parsed, invalid, raw_column="raw_value")
    query = alerts.writeStream.foreachBatch(_write_alerts).option(
        "checkpointLocation", _checkpoint("well", checkpoint_root)
    ).start()
    dlq.writeStream.foreachBatch(_write_dlq).option(
        "checkpointLocation", _checkpoint("well-dlq", checkpoint_root)
    ).start()
    query.awaitTermination()


def engine_job(spark, checkpoint_root: str, starting_offsets: str):
    from pyspark.sql import functions as F
    from pyspark.sql.types import (
        DoubleType,
        IntegerType,
        StringType,
        StructField,
        StructType,
    )

    raw = _read_kafka(spark, "atlas.scada.rig_engine_sensors", starting_offsets)
    envelope_schema = StructType(
        [
            StructField("event_id", StringType()),
            StructField("source_ts", StringType()),
            StructField("entity_id", StringType()),
            StructField("payload", StringType()),
        ]
    )
    parsed = raw.select(
        F.col("topic"),
        F.col("partition"),
        F.col("offset"),
        F.col("value").cast("string").alias("raw_value"),
        F.from_json(F.col("value").cast("string"), envelope_schema).alias("event"),
    )
    invalid = F.col("event.event_id").isNull() | F.col("event.payload").isNull()
    sensor_schema = StructType(
        [
            StructField("equipment_id", StringType()),
            StructField("drillship_id", StringType()),
            StructField("source_unit", IntegerType()),
            StructField("run_no", IntegerType()),
            StructField("cycle", IntegerType()),
            StructField("sensor_11", DoubleType()),
            StructField("sensor_12", DoubleType()),
            StructField("sensor_15", DoubleType()),
        ]
    )
    sensors = (
        parsed.filter(~invalid)
        .select(
            F.col("event.event_id").alias("event_id"),
            F.to_timestamp(F.col("event.source_ts")).alias("source_ts"),
            F.from_json(F.col("event.payload"), sensor_schema).alias("payload"),
        )
        .select("event_id", "source_ts", "payload.*")
    )
    health = F.broadcast(
        spark.read.parquet(
            "/data/lake/atlas/silver/intermediate/rig_engine_health_index.parquet"
        ).select(
            "equipment_id",
            "source_unit",
            "cycle",
            "health_index",
            "predicted_rul_cycles",
            "actual_rul_cycles",
        )
    )
    alerts = (
        sensors.join(health, ["equipment_id", "source_unit", "cycle"], "inner")
        .withColumn(
            "effective_rul",
            F.coalesce(F.col("predicted_rul_cycles"), F.col("actual_rul_cycles")),
        )
        .filter(F.col("effective_rul") < F.lit(30))
        .select(
            F.concat(
                F.lit("engine-rul:"),
                F.col("equipment_id"),
                F.lit(":"),
                F.col("source_unit"),
                F.lit(":"),
                F.col("cycle"),
            ).alias("alert_id"),
            F.lit("rig_engine_rul").alias("alert_type"),
            F.col("equipment_id").alias("entity_id"),
            F.when(F.col("effective_rul") < F.lit(10), F.lit("critical"))
            .otherwise(F.lit("warning"))
            .alias("severity"),
            F.col("source_ts").alias("event_ts"),
            F.current_timestamp().alias("detected_ts"),
            F.to_json(
                F.struct(
                    F.col("event_id").alias("source_event_id"),
                    F.col("drillship_id"),
                    F.col("source_unit"),
                    F.col("cycle"),
                    F.col("effective_rul").alias("predicted_rul_cycles"),
                    F.col("health_index"),
                )
            ).cast("string").alias("details"),
        )
        .dropDuplicates(["alert_id"])
    )
    dlq = _dlq_frame(parsed, invalid, raw_column="raw_value")
    query = alerts.writeStream.foreachBatch(_write_alerts).option(
        "checkpointLocation", _checkpoint("engine", checkpoint_root)
    ).start()
    dlq.writeStream.foreachBatch(_write_dlq).option(
        "checkpointLocation", _checkpoint("engine-dlq", checkpoint_root)
    ).start()
    query.awaitTermination()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("job", choices=("campaign", "well", "engine"))
    parser.add_argument("--checkpoint-root", default="/data/lake/atlas/checkpoints")
    parser.add_argument("--starting-offsets", default="earliest")
    parser.add_argument("--well-id")
    return parser


def main() -> None:
    args = _parser().parse_args()
    spark = _spark()
    if args.job == "campaign":
        campaign_job(spark, args.checkpoint_root, args.starting_offsets)
    elif args.job == "well":
        well_job(spark, args.checkpoint_root, args.starting_offsets, args.well_id)
    else:
        engine_job(spark, args.checkpoint_root, args.starting_offsets)


if __name__ == "__main__":
    main()
