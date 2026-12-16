select
    field_id as field_key,
    field_id,
    field_name,
    field_type,
    water_depth_m,
    first_oil_date,
    realisation_diff_usd_bbl,
    spread_rate_usd_day
from {{ ref('src_stg_field_master') }}
