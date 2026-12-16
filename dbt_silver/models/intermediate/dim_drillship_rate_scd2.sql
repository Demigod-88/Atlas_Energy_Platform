{{ config(materialized='external', location=silver_location('intermediate','dim_drillship_rate_scd2'), format='parquet', options={'compression':'zstd'}) }}
with rates as (select * from {{ ref('stg_rig_rate_history') }})
select drillship_id, valid_from, valid_to, dayrate_usd,
       row_number() over (partition by drillship_id order by valid_from desc) = 1 as is_current
from rates
