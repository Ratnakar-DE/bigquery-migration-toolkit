import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from schema_conversion import Column, convert_table, map_type


class TestMapType(unittest.TestCase):
    def test_integer_family(self):
        for legacy in ("BIGINT", "INTEGER", "SMALLINT", "BYTEINT"):
            self.assertEqual(map_type(legacy), "INT64")

    def test_strings_drop_length(self):
        self.assertEqual(map_type("VARCHAR(255)"), "STRING")
        self.assertEqual(map_type("CHAR(2)"), "STRING")

    def test_decimal_precision_boundary(self):
        self.assertEqual(map_type("DECIMAL(18,2)"), "NUMERIC")
        self.assertEqual(map_type("DECIMAL(38,9)"), "NUMERIC")
        self.assertEqual(map_type("DECIMAL(38,10)"), "BIGNUMERIC")

    def test_timestamp_with_precision(self):
        self.assertEqual(map_type("TIMESTAMP(6)"), "TIMESTAMP")

    def test_unknown_type_raises(self):
        with self.assertRaises(ValueError):
            map_type("XMLTYPE")


class TestConvertTable(unittest.TestCase):
    def test_partition_and_cluster(self):
        ddl = convert_table(
            "p", "d", "orders",
            [Column("order_id", "BIGINT", nullable=False),
             Column("ordered_at", "TIMESTAMP(6)")],
            partition_by="ordered_at",
            cluster_by=["order_id"],
        )
        self.assertIn("order_id INT64 NOT NULL", ddl)
        self.assertIn("PARTITION BY DATE(ordered_at)", ddl)
        self.assertIn("CLUSTER BY order_id", ddl)

    def test_bad_partition_column_raises(self):
        with self.assertRaises(ValueError):
            convert_table("p", "d", "t", [Column("a", "INTEGER")],
                          partition_by="nope")


if __name__ == "__main__":
    unittest.main()
