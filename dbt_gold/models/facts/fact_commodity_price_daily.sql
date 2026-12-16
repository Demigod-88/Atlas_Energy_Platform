select
    price_date,
    brent_usd_per_bbl,
    source_file
from {{ ref('src_stg_brent_price_daily') }}
