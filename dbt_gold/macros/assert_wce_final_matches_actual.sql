{% test wce_final_matches_actual(model) %}
with last_seq as (select well_id,phase_code,cost_category,max(snapshot_seq) snapshot_seq from {{ model }} group by 1,2,3) select f.* from {{ model }} f join last_seq l using(well_id,phase_code,cost_category,snapshot_seq) where abs(coalesce(f.wce_amount_usd,0)-coalesce(f.final_actual_usd,0))>0.02
{% endtest %}
