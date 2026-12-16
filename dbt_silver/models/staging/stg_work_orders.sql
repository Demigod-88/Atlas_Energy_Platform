{{ config(materialized='external', location=silver_location('staging','stg_work_orders'), format='parquet', options={'compression':'zstd'}) }}
select cast(work_order_id as varchar) as work_order_id, cast(equipment_id as varchar) as equipment_id,
       cast(drillship_id as varchar) as drillship_id, lower(trim(cast(wo_type as varchar))) as wo_type,
       lower(trim(cast(priority as varchar))) as priority, cast(opened_at as timestamp) as opened_at_utc,
       try_cast(closed_at as timestamp) as closed_at_utc, lower(trim(cast(status as varchar))) as status,
       cast(technician_id as varchar) as technician_id, cast(fault_code_id as varchar) as fault_code_id,
       try_cast(linked_npt_id as varchar) as linked_npt_id
from {{ source('bronze','work_orders') }}
qualify row_number() over (partition by work_order_id order by ingest_ts desc, batch_id desc) = 1
