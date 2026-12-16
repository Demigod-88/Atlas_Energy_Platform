select
    test_id,
    well_id,
    test_date,
    zone_no,
    step_no,
    injection_rate_sm3d,
    pressure_bar,
    injectivity_index
from {{ ref('src_stg_injectivity_test_results') }}
