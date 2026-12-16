select
    field_id,
    month,
    cost_category,
    opex_usd,
    md5(field_id || '|' || month::text || '|' || cost_category)
        as field_opex_key
from {{ ref('src_stg_field_opex') }}
