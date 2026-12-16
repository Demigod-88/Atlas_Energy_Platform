select a.well_id, a.well_version_id, b.well_version_id
from {{ ref('dim_well_scd2') }} a
join {{ ref('dim_well_scd2') }} b
  on a.well_id = b.well_id and a.well_version_id < b.well_version_id
 and a.valid_to_ts is not null and b.valid_to_ts is not null
 and a.valid_from_ts < b.valid_to_ts and b.valid_from_ts < a.valid_to_ts
