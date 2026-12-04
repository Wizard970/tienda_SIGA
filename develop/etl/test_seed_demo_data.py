import csv
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from seed_demo_data import (
    CSV_HEADER,
    SEED_SIZE,
    _EXPECTED_COUNTS,
    generate_csv,
    iter_csv_records,
)


class DemoCsvTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.csv_path = Path(temporary_directory.name) / "demo.csv"

    def test_generated_csv_has_expected_rows_per_operational_table(self) -> None:
        written_counts = generate_csv(self.csv_path)
        loaded_counts = Counter()
        for table, _ in iter_csv_records(self.csv_path):
            loaded_counts[table] += 1

        self.assertEqual(written_counts, _EXPECTED_COUNTS)
        self.assertEqual(dict(loaded_counts), _EXPECTED_COUNTS)
        self.assertEqual(sum(loaded_counts.values()), SEED_SIZE * 15)

    def test_rejects_csv_with_an_unexpected_header(self) -> None:
        with self.csv_path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(("table", "payload"))

        with self.assertRaisesRegex(ValueError, "encabezado"):
            list(iter_csv_records(self.csv_path))

    def test_master_csv_header_is_table_and_record_json(self) -> None:
        self.assertEqual(CSV_HEADER, ("table_name", "record_json"))


if __name__ == "__main__":
    unittest.main()
