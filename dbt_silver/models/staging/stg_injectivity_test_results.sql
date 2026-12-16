{{ config(materialized='external', location=silver_location('staging','stg_injectivity_test_results'), format='parquet', options={'compression':'zstd'}) }}
select cast(test_id as varchar) as test_id, cast(well_id as varchar) as well_id,
       cast(zone_no as integer) as zone_no, cast(test_date as date) as test_date,
       cast(step_no as integer) as step_no, cast(injection_rate_sm3d as decimal(18,3)) as injection_rate_sm3d,
       cast(pressure_bar as decimal(12,3)) as pressure_bar,
       cast(injectivity_index as decimal(18,6)) as injectivity_index
from {{ source('bronze','injectivity_test_results') }}
qualify row_number() over (partition by test_id, step_no order by ingest_ts desc, batch_id desc) = 1
