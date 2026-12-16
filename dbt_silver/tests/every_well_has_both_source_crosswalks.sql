select well_id
from {{ ref('xwalk_well_source_conformed') }}
group by well_id
having count(distinct source_dataset) <> 2
