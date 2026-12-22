"""Convert legacy (Teradata-style) column definitions to BigQuery DDL.

Portfolio example: original code illustrating the type-mapping and
partition/cluster decisions from a large warehouse migration. The rule
that matters most is at the bottom of ``map_type``: an unmapped type
raises. In a 400-table migration, failing loudly on one table is far
cheaper than silently landing the wrong type on all of them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Column:
    name: str
    legacy_type: str
    nullable: bool = True


# Legacy types that map cleanly, keyed by the base type name.
_SIMPLE_TYPES = {
    "BIGINT": "INT64",
    "INTEGER": "INT64",
    "INT": "INT64",
    "SMALLINT": "INT64",
    "BYTEINT": "INT64",
    "FLOAT": "FLOAT64",
    "DOUBLE": "FLOAT64",
    "DATE": "DATE",
    "TIME": "TIME",
    "TIMESTAMP": "TIMESTAMP",
    "BLOB": "BYTES",
    "BYTE": "BYTES",
    "VARBYTE": "BYTES",
}

_STRING_TYPES = {"VARCHAR", "CHAR", "CHARACTER", "CLOB", "LONG VARCHAR"}
_NUMERIC_TYPES = {"DECIMAL", "NUMERIC", "NUMBER"}


def map_type(legacy_type: str) -> str:
    """Map one legacy type string (e.g. ``DECIMAL(18,2)``) to BigQuery."""
    raw = legacy_type.strip().upper()
    match = re.match(r"^([A-Z ]+?)(?:\((\d+)(?:,(\d+))?\))?$", raw)
    if not match:
        raise ValueError(f"Cannot parse legacy type: {legacy_type!r}")
    base, precision, scale = match.group(1).strip(), match.group(2), match.group(3)

    if base in _SIMPLE_TYPES:
        return _SIMPLE_TYPES[base]
    if base in _STRING_TYPES:
        # BigQuery STRING has no length; keep the constraint in the
        # validation layer instead of pretending DDL enforces it.
        return "STRING"
    if base in _NUMERIC_TYPES:
        p = int(precision) if precision else 38
        s = int(scale) if scale else 0
        # NUMERIC holds precision 38 / scale 9; beyond that, BIGNUMERIC.
        if p <= 38 and s <= 9:
            return "NUMERIC"
        return "BIGNUMERIC"
    raise ValueError(
        f"No BigQuery mapping for legacy type {legacy_type!r}. "
        "Add an explicit mapping instead of guessing."
    )


def convert_table(
    project: str,
    dataset: str,
    table: str,
    columns: list[Column],
    partition_by: str | None = None,
    cluster_by: list[str] | None = None,
) -> str:
    """Generate CREATE TABLE DDL for the migrated table.

    Partition on the column every query filters by (usually an event
    date/timestamp); cluster on the columns used for joins and
    selective filters. Both decisions are cheaper to make at DDL time
    than after 400 tables have landed unpartitioned.
    """
    names = {c.name for c in columns}
    if partition_by and partition_by not in names:
        raise ValueError(f"partition_by column {partition_by!r} not in columns")
    for col in cluster_by or []:
        if col not in names:
            raise ValueError(f"cluster_by column {col!r} not in columns")

    lines = []
    for col in columns:
        suffix = "" if col.nullable else " NOT NULL"
        lines.append(f"  {col.name} {map_type(col.legacy_type)}{suffix}")

    ddl = [f"CREATE TABLE `{project}.{dataset}.{table}` ("]
    ddl.append(",\n".join(lines))
    ddl.append(")")
    if partition_by:
        ddl.append(f"PARTITION BY DATE({partition_by})")
    if cluster_by:
        ddl.append(f"CLUSTER BY {', '.join(cluster_by)}")
    return "\n".join(ddl) + ";"


if __name__ == "__main__":
    demo = convert_table(
        project="my-project",
        dataset="warehouse",
        table="orders",
        columns=[
            Column("order_id", "BIGINT", nullable=False),
            Column("customer_id", "INTEGER"),
            Column("order_total", "DECIMAL(18,2)"),
            Column("status", "VARCHAR(20)"),
            Column("ordered_at", "TIMESTAMP(6)"),
        ],
        partition_by="ordered_at",
        cluster_by=["customer_id", "status"],
    )
    print(demo)
