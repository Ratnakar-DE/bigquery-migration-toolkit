# BigQuery Migration Toolkit

Small, readable versions of the patterns I use when moving a legacy warehouse (Teradata, in my recent work) onto BigQuery. The production migration I led covered 400+ tables with a zero-downtime cutover; this repo distills the three pieces that matter most on every table:

1. **Schema conversion** — map legacy column types to BigQuery types, and generate partitioned/clustered DDL instead of dumping a heap table and hoping.
2. **Reconciliation** — prove source and target agree: row counts, key-level checks, and checksums over the columns that matter.
3. **Cutover evidence** — a report a stakeholder can read and sign, not a pile of query results.

> Portfolio example: original code with sample schemas, inspired by production migration work. No proprietary code or data.

## Layout

```
schema_conversion.py     Teradata-ish type mapping + DDL generation
reconciliation.sql       Row-count, checksum, and key-diff queries
examples/orders_ddl.sql  Example partitioned + clustered target table
tests/test_schema_conversion.py
```

## How it works

```python
from schema_conversion import Column, convert_table

columns = [
    Column("order_id", "BIGINT", nullable=False),
    Column("customer_id", "INTEGER"),
    Column("order_total", "DECIMAL(18,2)"),
    Column("ordered_at", "TIMESTAMP(6)"),
]

ddl = convert_table(
    project="my-project", dataset="warehouse", table="orders",
    columns=columns, partition_by="ordered_at", cluster_by=["customer_id"],
)
print(ddl)
```

Type mapping handles the usual traps: `VARCHAR(n)` → `STRING`, `DECIMAL(p,s)` → `NUMERIC` (or `BIGNUMERIC` when precision demands it), `TIMESTAMP(6)` → `TIMESTAMP`, `BYTEINT` → `INT64`. Anything unmapped raises instead of silently guessing — in a migration, a loud failure on table 12 is cheaper than a quiet one on table 400.

## Reconciliation approach

For each table, in order:

1. **Row counts** per partition/day — catches missing loads fast.
2. **Aggregate checksums** — `SUM`, `COUNT DISTINCT`, and a hash over key columns; catches value drift counts can't see.
3. **Key-level diff** — full outer join on the primary key for the rows that disagree; this is the list you actually debug from.

`reconciliation.sql` has all three, parameterized by table and date column.

## Run the tests

```bash
python3 -m pytest tests/ -q   # or: python3 -m unittest discover tests
```

No cloud account needed — the conversion logic is pure Python, and the SQL is meant to be read and adapted.

## License

MIT
