{% test cost_variance_identity(model) %}
select * from {{ model }} where abs(coalesce(actual_minus_afe_usd,0)-coalesce(time_effect_usd,0)-coalesce(rate_effect_usd,0)-coalesce(other_effect_usd,0)) > 0.02
{% endtest %}
