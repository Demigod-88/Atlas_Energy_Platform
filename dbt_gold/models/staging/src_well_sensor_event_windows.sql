select * from {{ source('atlas_stg', 'well_sensor_event_windows') }}
