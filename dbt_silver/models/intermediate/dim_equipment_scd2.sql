{{ config(materialized='external', location=silver_location('intermediate','dim_equipment_scd2'), format='parquet', options={'compression':'zstd'}) }}
with runs as (
    select x.*, e.equipment_type, e.install_date,
           row_number() over (partition by x.equipment_id order by x.run_no desc) as run_rank
    from {{ ref('stg_xwalk_equipment_source') }} x
    join {{ ref('stg_equipment') }} e using (equipment_id)
)
select equipment_id, drillship_id, equipment_type, source_unit, source_subset, run_no,
       valid_from, valid_to, unit_cycles, cycles_used, ends_in_failure,
       run_rank = 1 as is_current
from runs
