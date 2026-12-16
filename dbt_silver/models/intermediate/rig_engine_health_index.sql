{{ config(materialized='external', location=silver_location('intermediate','rig_engine_health_index'), format='parquet', options={'compression':'zstd'}) }}
with baseline as (
    select unit,
           first(sensor_11 order by cycle) as base_11,
           first(sensor_12 order by cycle) as base_12,
           first(sensor_15 order by cycle) as base_15
    from {{ source('bronze','rig_engine_sensor_cycles') }}
    group by unit
),
mapped as (
    select x.equipment_id, x.drillship_id, x.run_no, x.source_unit, x.valid_from,
           x.unit_cycles, x.cycles_used, x.ends_in_failure,
           cast(c.cycle as integer) as cycle,
           cast(x.unit_cycles - c.cycle as integer) as actual_rul_cycles,
           cast(c.sensor_11 as double) as sensor_11,
           cast(c.sensor_12 as double) as sensor_12,
           cast(c.sensor_15 as double) as sensor_15,
           b.base_11, b.base_12, b.base_15
    from {{ source('bronze','rig_engine_sensor_cycles') }} c
    join {{ ref('stg_xwalk_equipment_source') }} x
      on cast(c.unit as integer) = x.source_unit
     and cast(c.cycle as integer) <= x.cycles_used
    join baseline b on b.unit = cast(c.unit as integer)
),
health as (
    select *,
           greatest(0.0, 1.0 - least(1.0,
             (abs(sensor_11-base_11)/nullif(abs(base_11),0)
              + abs(sensor_12-base_12)/nullif(abs(base_12),0)
              + abs(sensor_15-base_15)/nullif(abs(base_15),0)) / 3.0 / 0.25
           )) as health_index,
           cast(valid_from + (cycle-1) * interval '1 day' as timestamp) as cycle_timestamp
    from mapped
),
windowed as (
    select *,
           lag(health_index, 29) over (partition by equipment_id, run_no order by cycle) as health_30_cycles_ago,
           lag(cycle, 29) over (partition by equipment_id, run_no order by cycle) as cycle_30_cycles_ago
    from health
),
predicted as (
    select *,
           case when health_30_cycles_ago is not null and health_index < health_30_cycles_ago
                then (health_index-health_30_cycles_ago)
                     / nullif(cycle-cycle_30_cycles_ago,0)
                else null end as health_slope
    from windowed
)
select equipment_id, drillship_id, run_no, source_unit, cycle_timestamp,
       cycle, unit_cycles, health_index, actual_rul_cycles,
       case when health_slope < 0
            then greatest(0, floor((health_index - 0.20) / -health_slope)::integer)
            else null end as predicted_rul_cycles,
       case when health_slope < 0
            then greatest(0, floor((health_index - 0.20) / -health_slope)::integer) < 30
            else false end as rul_warning,
       case when health_slope < 0
            then greatest(0, floor((health_index - 0.20) / -health_slope)::integer) < 10
            else false end as rul_critical,
       health_slope, ends_in_failure
from predicted
