select
    equipment_id as equipment_key,
    equipment_id,
    drillship_id,
    equipment_type,
    source_unit,
    source_subset,
    run_no,
    valid_from,
    valid_to,
    unit_cycles,
    cycles_used,
    ends_in_failure,
    is_current,
    md5(
        concat_ws(
            '|',
            equipment_id,
            coalesce(valid_from::text, ''),
            coalesce(run_no::text, '')
        )
    ) as equipment_version_key
from {{ ref('src_dim_equipment_scd2') }}
