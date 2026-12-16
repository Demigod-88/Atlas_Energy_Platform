{{ config(materialized='external', location=silver_location('staging','stg_smart_completion_equipment'), format='parquet', options={'compression':'zstd'}) }}
select cast(component_id as varchar) as component_id, upper(trim(cast(design_code as varchar))) as design_code,
       cast(zone_no as integer) as zone_no, cast(well_id as varchar) as well_id,
       cast(assembly_name as varchar) as assembly_name, lower(trim(cast(component_type as varchar))) as component_type,
       cast(description as varchar) as description, cast(quantity as integer) as quantity,
       cast(unit_cost_usd as decimal(18,2)) as unit_cost_usd, cast(vendor as varchar) as vendor,
       cast(delivered_date as date) as delivered_date
from {{ source('bronze','smart_completion_equipment') }}
qualify row_number() over (partition by component_id order by ingest_ts desc, batch_id desc) = 1
