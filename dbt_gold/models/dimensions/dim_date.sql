with calendar as (
    select d::date as date_day
    from
        generate_series(
            date '1987-01-01', date '2026-12-31', interval '1 day'
        ) as g (d)
)

select
    date_day,
    (
        extract(year from date_day)::int * 10000
        + extract(month from date_day)::int * 100
        + extract(day from date_day)::int
    ) as date_key,
    extract(year from date_day)::int as "year", -- noqa: RF04, RF06
    extract(quarter from date_day)::int as "quarter", -- noqa: RF04, RF06
    extract(month from date_day)::int as "month", -- noqa: RF04, RF06
    to_char(date_day, 'Month') as month_name,
    to_char(date_day, 'Mon') as month_short,
    extract(day from date_day)::int as "day_of_month", -- noqa: RF04, RF06
    extract(isodow from date_day)::int as iso_weekday,
    to_char(date_day, 'Day') as "weekday_name", -- noqa: RF04, RF06
    extract(isodow from date_day) in (6, 7) as "is_weekend", -- noqa: RF04, RF06
    date_trunc('week', date_day)::date as week_start,
    date_trunc('month', date_day)::date as month_start
from calendar
