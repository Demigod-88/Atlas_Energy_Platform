select
    phase_code as phase_key,
    phase_code,
    phase_name,
    category,
    sequence_no,
    applies_to_types
from {{ ref('src_stg_phase_catalog') }}
