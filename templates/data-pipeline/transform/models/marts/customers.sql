-- One row per customer, including those who never ordered.
select
    c.customer_id,
    c.customer_name,
    c.country,
    c.created_at,
    count(o.order_id) as paid_orders,
    coalesce(sum(o.amount), 0) as revenue,
    min(o.ordered_at) as first_order_at,
    max(o.ordered_at) as last_order_at
from {{ ref('stg_customers') }} as c
left join {{ ref('stg_orders') }} as o
    on o.customer_id = c.customer_id and o.status = 'paid'
group by all
