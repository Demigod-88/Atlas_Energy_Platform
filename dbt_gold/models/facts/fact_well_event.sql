select -- noqa: ST06
    well_id,
    source_instance,
    event_minute_utc,
    class_label as event_class,
    state_label as event_state,
    has_event_label,
    source_readings,
    event_minute_utc::date as event_date,
    md5(well_id || '|' || source_instance || '|' || event_minute_utc::text)
        as well_event_key,
    null::numeric as detection_lead_time_minutes
from {{ ref('src_well_sensor_event_windows') }}
where has_event_label
