select r.well_id, r.rate_date, w.actual_first_rate_date
from {{ ref('stg_well_rate_daily') }} r
join {{ ref('stg_well_master') }} w using (well_id)
where r.rate_date < w.actual_first_rate_date
