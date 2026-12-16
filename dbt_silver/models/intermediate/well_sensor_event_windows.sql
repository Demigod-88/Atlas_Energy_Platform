{{ config(materialized='external', location=silver_location('intermediate','well_sensor_event_windows'), format='parquet', options={'compression':'zstd'}) }}
with source_rows as (
    select regexp_extract(source_file, '(WELL-[0-9]+)') as source_instance,
           cast("timestamp" as timestamp) as source_ts,
           cast(class as varchar) as class_label, cast(state as varchar) as state_label,
           try_cast("P-PDG" as decimal(18,3)) as downhole_pressure,
           try_cast("P-TPT" as decimal(18,3)) as tubing_pressure,
           try_cast("T-PDG" as decimal(18,3)) as downhole_temperature,
           try_cast("T-TPT" as decimal(18,3)) as tubing_temperature,
           try_cast("QGL" as decimal(18,3)) as gas_lift_rate,
           try_cast("QBS" as decimal(18,3)) as base_sensor_rate
    from {{ source('bronze','well_sensor_readings') }}
),
mapped as (
    select s.*, x.well_id,
           (s.source_ts + x.date_shift_days * interval '1 day') at time zone 'UTC' as event_minute_utc,
           date_trunc('minute', s.source_ts) as source_minute
    from source_rows s
    join {{ ref('xwalk_well_source_conformed') }} x
      on x.source_dataset = 'Petrobras 3W' and x.source_instance = s.source_instance
),
windows as (
    select well_id, source_instance, source_minute,
           min(event_minute_utc) as event_minute_utc,
           round(avg(downhole_pressure), 1) as avg_downhole_pressure,
           round(max(downhole_pressure), 2) as max_downhole_pressure,
           round(avg(tubing_pressure), 1) as avg_tubing_pressure,
           round(avg(downhole_temperature), 1) as avg_downhole_temperature,
           round(max(downhole_temperature), 2) as max_downhole_temperature,
           round(avg(tubing_temperature), 1) as avg_tubing_temperature,
           round(avg(gas_lift_rate), 1) as avg_gas_lift_rate,
           round(avg(base_sensor_rate), 1) as avg_base_sensor_rate,
           max(class_label) as class_label, max(state_label) as state_label,
           bool_or(class_label is not null or state_label is not null) as has_event_label,
           count(*) as source_readings
    from mapped
    group by well_id, source_instance, source_minute
)
select * from windows
