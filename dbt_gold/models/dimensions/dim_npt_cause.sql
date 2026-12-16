select
    cause_category as npt_cause_key,
    cause_category
from (select distinct cause_category from {{ ref('src_stg_npt_events') }}) as c
