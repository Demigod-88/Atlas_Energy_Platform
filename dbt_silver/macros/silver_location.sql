{% macro silver_location(layer, model_name) -%}
  {{ return(env_var('ATLAS_LAKE_ROOT') ~ '/silver/' ~ layer ~ '/' ~ model_name ~ '.parquet') }}
{%- endmacro %}
