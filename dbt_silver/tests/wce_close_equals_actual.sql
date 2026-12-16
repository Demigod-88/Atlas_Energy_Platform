select w.well_id, w.phase_code, w.cost_category
from {{ ref('stg_wce_snapshots') }} w
join {{ ref('stg_actual_spend') }} a
  on a.well_id = w.well_id and a.phase_code = w.phase_code and a.cost_category = w.cost_category
where w.snapshot_seq = 6 and w.wce_amount_usd <> a.amount_usd
