select
    customer_id,
    trim(name) as customer_name,
    upper(country) as country,
    cast(created_at as timestamp) as created_at
from {{ source('raw', 'customers') }}
