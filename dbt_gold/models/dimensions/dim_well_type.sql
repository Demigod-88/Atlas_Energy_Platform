select
    well_type as well_type_key,
    well_type
from (select distinct well_type from {{ ref('src_stg_well_master') }}) as c
