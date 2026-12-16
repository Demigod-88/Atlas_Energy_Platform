select * from {{ source('atlas_stg', 'stg_brent_price_daily') }}
