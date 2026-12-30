"""Checks the published data files against each other. Run: python -m pytest test_data.py

The page reads donnees.js while validate.py reads aggregats.json: if one file is regenerated without
the others, the page and the published figures no longer agree."""

import json
import re
import statistics
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def page_data() -> dict:
    """Every `window.NAME = <json>` of donnees.js, by name."""
    text, decoder = read("donnees.js"), json.JSONDecoder()
    return {m.group(1): decoder.raw_decode(text, m.end())[0]
            for m in re.finditer(r"window\.(\w+)\s*=\s*", text)}


class PublishedDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agg, cls.grid = json.loads(read("aggregats.json")), json.loads(read("grille.json"))
        cls.months = cls.agg["months"]

    def test_page_loads_the_same_data_as_the_json_files(self):
        contents = list(page_data().values())
        self.assertEqual(len(contents), 2)
        self.assertIn(self.agg, contents)
        self.assertIn(self.grid, contents)

    def test_months_are_unique_and_without_gap(self):
        index = [m["year"] * 12 + m["month"] for m in self.months]
        self.assertEqual(index, list(range(index[0], index[0] + len(index))))

    def test_usual_level_is_the_median_of_the_reference_years(self):
        for month in range(1, 13):
            rows = [m for m in self.months if m["month"] == month]
            values = [m["snpp"] for m in rows if 2012 <= m["year"] <= 2025 and m["snpp"] is not None]
            for m in rows:
                self.assertAlmostEqual(m["median"], statistics.median(values), places=1, msg=f"month {month}")

    def test_anomaly_follows_from_detections_and_usual_level(self):
        for m in self.months:
            if m["snpp"] is None:
                self.assertIsNone(m["anomaly_pct"])
            else:
                expected = (m["snpp"] - m["median"]) / m["median"] * 100
                self.assertAlmostEqual(m["anomaly_pct"], expected, delta=0.06, msg=f"{m['year']}-{m['month']}")

    def test_map_cells_add_up_to_the_calendar(self):
        for m in self.months:
            if m["snpp"] is not None:
                key = f"{m['year']}-{m['month']:02d}"
                self.assertEqual(sum(c[2] for c in self.grid["cells"].get(key, [])), m["snpp"], key)


if __name__ == "__main__":
    unittest.main(verbosity=2)
