select
    cost_category as cost_category_key,
    cost_category
from
    (select distinct cost_category from {{ ref('src_stg_afe_phase_cost') }}
    ) as c
