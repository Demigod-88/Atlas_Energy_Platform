{{ config(materialized='external', location=silver_location('staging','stg_equipment'), format='parquet', options={'compression':'zstd'}) }}
select cast(equipment_id as varchar) as equipment_id, cast(drillship_id as varchar) as drillship_id,
       cast(equipment_type as varchar) as equipment_type, cast(install_date as date) as install_date,
       cast(source_unit_ref as varchar) as source_unit_ref
from {{ source('bronze','equipment') }}
qualify row_number() over (partition by equipment_id order by ingest_ts desc, batch_id desc) = 1
