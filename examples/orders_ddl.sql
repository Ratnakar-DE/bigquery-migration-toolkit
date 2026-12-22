-- Example target DDL produced by schema_conversion.convert_table().
-- Partitioned by order date (every report filters on it), clustered by
-- customer and status (the two selective filters dashboards actually use).

CREATE TABLE `my-project.warehouse.orders` (
  order_id INT64 NOT NULL,
  customer_id INT64,
  order_total NUMERIC,
  status STRING,
  ordered_at TIMESTAMP
)
PARTITION BY DATE(ordered_at)
CLUSTER BY customer_id, status;
