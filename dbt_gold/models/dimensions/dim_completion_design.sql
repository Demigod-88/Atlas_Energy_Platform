select
    design_code as completion_design_key,
    design_code,
    design_name,
    well_role,
    zone_count,
    tubing_type,
    design_description
from {{ ref('src_stg_completion_design_catalog') }}
