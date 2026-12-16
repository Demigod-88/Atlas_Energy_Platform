{{ config(materialized='external', location=silver_location('intermediate','dim_well_scd2'), format='parquet', options={'compression':'zstd'}) }}
with campaign as (
    select campaign_id, planned_start_date from {{ ref('stg_campaign_master') }}
),
execution as (
    select well_id, min(actual_start_ts_utc) as actual_start_ts, max(actual_end_ts_utc) as actual_end_ts
    from {{ ref('stg_phase_execution') }}
    group by well_id
),
base as (
    select w.*, c.planned_start_date, e.actual_start_ts, e.actual_end_ts
    from {{ ref('stg_well_master') }} w
    join campaign c using (campaign_id)
    left join execution e using (well_id)
),
versions as (
    select *, 'planned' as lifecycle_status,
           cast(planned_start_date as timestamp) as valid_from_ts,
           actual_start_ts as valid_to_ts
    from base
    union all
    select *, 'in_progress',
           actual_start_ts, actual_end_ts
    from base where actual_start_ts is not null
    union all
    select *, 'delivered',
           actual_end_ts, cast(null as timestamp)
    from base where actual_end_ts is not null
)
select
    md5(well_id || '|' || lifecycle_status || '|' || cast(valid_from_ts as varchar)) as well_version_id,
    well_id, field_id, campaign_id, sequence_in_campaign, well_name, well_type,
    completion_design, zone_count, target_depth_m, planned_first_rate_date, actual_first_rate_date,
    planned_initial_rate, rate_unit, lifecycle_status, valid_from_ts, valid_to_ts,
    valid_to_ts is null as is_current
from versions
where valid_from_ts is not null and (valid_to_ts is null or valid_from_ts < valid_to_ts)
