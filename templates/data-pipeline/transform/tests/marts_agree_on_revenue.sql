-- Both marts add up the same orders. Fails if the totals differ.
with totals as (
    select
        (select sum(revenue) from {{ ref('customers') }}) as by_customer,
        (select sum(revenue) from {{ ref('daily_revenue') }}) as by_day
)
select * from totals where by_customer is distinct from by_day
