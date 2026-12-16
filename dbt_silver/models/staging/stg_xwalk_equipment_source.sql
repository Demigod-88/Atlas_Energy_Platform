{{ config(materialized='external', location=silver_location('staging','stg_xwalk_equipment_source'), format='parquet', options={'compression':'zstd'}) }}
select cast(equipment_id as varchar) as equipment_id, cast(drillship_id as varchar) as drillship_id,
       cast(source_dataset as varchar) as source_dataset, cast(source_subset as varchar) as source_subset,
       cast(source_unit as integer) as source_unit, cast(run_no as integer) as run_no,
       cast(valid_from as date) as valid_from, cast(valid_to as date) as valid_to,
       cast(unit_cycles as integer) as unit_cycles, cast(cycles_used as integer) as cycles_used,
       cast(ends_in_failure as boolean) as ends_in_failure
from {{ source('bronze','xwalk_equipment_source') }}
qualify row_number() over (partition by equipment_id, run_no order by ingest_ts desc, batch_id desc) = 1
