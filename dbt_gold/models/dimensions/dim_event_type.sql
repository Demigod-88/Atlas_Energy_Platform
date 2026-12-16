select
    class_label,
    state_label,
    has_event_label,
    md5(
        concat_ws(
            '|',
            coalesce(class_label, ''),
            coalesce(state_label, ''),
            has_event_label::text
        )
    ) as event_type_key
from {{ ref('src_well_sensor_event_windows') }}
group by class_label, state_label, has_event_label
