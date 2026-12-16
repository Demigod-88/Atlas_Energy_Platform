select
    campaign_id as campaign_key,
    campaign_id,
    campaign_name,
    field_id,
    primary_drillship_id,
    planned_start_date,
    planned_end_date,
    actual_start_date,
    actual_end_date,
    planned_well_count,
    status
from {{ ref('src_stg_campaign_master') }}
