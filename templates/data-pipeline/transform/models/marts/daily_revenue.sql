-- One row per day with paid orders.
select
    cast(ordered_at as date) as day,
    count(*) as orders,
    count(distinct customer_id) as customers,
    sum(amount) as revenue
from {{ ref('stg_orders') }}
where status = 'paid'
group by all
order by day
