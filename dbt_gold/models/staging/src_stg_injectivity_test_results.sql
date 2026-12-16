select * from {{ source('atlas_stg', 'stg_injectivity_test_results') }}
