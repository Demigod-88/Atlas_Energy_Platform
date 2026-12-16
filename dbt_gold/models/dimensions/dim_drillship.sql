select
    r.drillship_id as drillship_key,
    r.drillship_id,
    d.drillship_name,
    d.build_year,
    d.water_depth_rating_m,
    d.contractor,
    r.valid_from,
    r.valid_to,
    r.dayrate_usd,
    r.is_current,
    md5(r.drillship_id || '|' || r.valid_from::text) as drillship_rate_key
from {{ ref('src_dim_drillship_rate_scd2') }} as r
inner join
    {{ ref('src_stg_drillship_reference') }} as d
    on r.drillship_id = d.drillship_id
