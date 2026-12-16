select
    entity_id as fault_code_key,
    entity_id as fault_code_id,
    label as fault_code,
    detail as description
from {{ ref('src_stg_cmms_reference') }}
where entity_type = 'fault_code'
