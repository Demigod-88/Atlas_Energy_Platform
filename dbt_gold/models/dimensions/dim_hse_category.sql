select
    category as hse_category_key,
    category as hse_category
from (select distinct category from {{ ref('src_stg_hse_incidents') }}) as c
