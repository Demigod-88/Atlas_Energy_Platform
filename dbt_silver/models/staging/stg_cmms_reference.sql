{{ config(materialized='external', location=silver_location('staging','stg_cmms_reference'), format='parquet', options={'compression':'zstd'}) }}
select 'technician' as entity_type, cast(technician_id as varchar) as entity_id,
       cast(technician_name as varchar) as label, lower(trim(cast(trade as varchar))) as detail
from {{ source('bronze','technicians') }}
union all
select 'fault_code', cast(fault_code_id as varchar), cast(fault_code as varchar), cast(description as varchar)
from {{ source('bronze','fault_codes') }}
