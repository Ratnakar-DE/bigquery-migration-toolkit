-- Reconciliation queries for a warehouse migration cutover.
--
-- Run these per table, in order. Each step answers a narrower question
-- than the one before: "did everything arrive?", "do the values agree?",
-- "exactly which keys disagree?". Replace the project/dataset/table
-- placeholders and the date column for your table.
--
-- Portfolio example with sample table names; adapt freely.

-- 1) Row counts per day: catches missing or duplicated loads fast.
SELECT
  DATE(ordered_at) AS day,
  COUNT(*) AS target_rows
FROM `my-project.warehouse.orders`
GROUP BY day
ORDER BY day;
-- Compare against the same query on the source system. Any day that
-- differs goes to step 3; matching counts alone are not proof.

-- 2) Aggregate checksums: catches value drift that counts cannot see.
SELECT
  COUNT(*) AS row_count,
  COUNT(DISTINCT order_id) AS distinct_keys,
  SUM(order_total) AS total_amount,
  -- Hash over the key + amount pairs so a swapped value still shows up.
  SUM(FARM_FINGERPRINT(CONCAT(CAST(order_id AS STRING), ':', CAST(order_total AS STRING)))) AS pair_checksum
FROM `my-project.warehouse.orders`
WHERE DATE(ordered_at) = DATE '2026-01-01';
-- Run the equivalent on the source extract for the same day and diff
-- every column. All four must match before the table is signed off.

-- 3) Key-level diff: the actual debug list.
-- Assumes the source extract landed in a staging table with the same keys.
SELECT
  COALESCE(src.order_id, tgt.order_id) AS order_id,
  CASE
    WHEN src.order_id IS NULL THEN 'missing_in_source'
    WHEN tgt.order_id IS NULL THEN 'missing_in_target'
    ELSE 'value_mismatch'
  END AS issue,
  src.order_total AS source_total,
  tgt.order_total AS target_total
FROM `my-project.staging.orders_source_extract` AS src
FULL OUTER JOIN `my-project.warehouse.orders` AS tgt
  ON src.order_id = tgt.order_id
WHERE src.order_id IS NULL
   OR tgt.order_id IS NULL
   OR src.order_total != tgt.order_total
ORDER BY order_id
LIMIT 1000;
