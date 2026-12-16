{{ config(materialized='external', location=silver_location('intermediate','xwalk_well_source_conformed'), format='parquet', options={'compression':'zstd'}) }}
with volve as (
    select cast(well_id as varchar) as well_id, 'Volve' as source_dataset,
           cast(source_well_code as varchar) as source_well_code,
           cast(null as varchar) as source_instance, cast(date_shift_days as integer) as date_shift_days,
           cast(rate_scale as double) as rate_scale
    from {{ source('bronze','xwalk_well_source') }}
    qualify row_number() over (partition by well_id order by ingest_ts desc, batch_id desc) = 1
),
wells as (
    select well_id, actual_first_rate_date,
           row_number() over (order by well_id) as well_no
    from {{ ref('stg_well_master') }}
),
instances as (
    select cast(source_instance as varchar) as source_instance,
           cast(first_timestamp as timestamp) as first_timestamp,
           row_number() over (order by source_instance) as source_no,
           count(*) over () as source_count
    from {{ source('bronze','well_source_instances') }}
),
three_w as (
    select w.well_id, 'Petrobras 3W' as source_dataset,
           cast(null as varchar) as source_well_code, i.source_instance,
           date_diff('day', cast(i.first_timestamp as date), w.actual_first_rate_date)::integer as date_shift_days,
           cast(null as double) as rate_scale
    from wells w
    join instances i on ((w.well_no - 1) % i.source_count) = (i.source_no - 1)
)
select * from volve
union all
select * from three_w
