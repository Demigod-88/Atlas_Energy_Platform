select
    equipment_id,
    drillship_id,
    cycle_timestamp::date as engine_date,
    run_no,
    cycle,
    health_index,
    actual_rul_cycles,
    predicted_rul_cycles,
    md5(equipment_id || '|' || cycle_timestamp::text) as engine_day_key,
    case
        when rul_critical then 'critical' when rul_warning then 'warning' else
            'normal'
    end as alert_level
from {{ ref('src_rig_engine_health_index') }}
