select *
from {{ ref('stg_cost_variance_decomposition') }}
where actual_minus_afe_usd <> time_effect_usd + rate_effect_usd + other_effect_usd
