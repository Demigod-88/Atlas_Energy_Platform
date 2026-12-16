select *
from {{ ref('quarantine_daily_report') }}
where reason_code is null
