select * from {{ source('atlas_stg', 'stg_cost_variance_decomposition') }}
