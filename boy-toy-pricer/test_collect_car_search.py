"""Run without Playwright/network: python -m unittest discover -s boy-toy-pricer -p test_collect_car_search.py."""
import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("collector", Path(__file__).with_name("collect_car_search.py"))
collector = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(collector)


def row(**changes):
    value = {"listing_id": "listing-1", "title": "2021 Audi RS6 Avant", "description": "Gasoline AWD",
             "vin": "WUA1CBF25MN908603", "price": "$100,000", "mileage": "23,700 mi.",
             "link": "https://example.com/car", "site_code": "example", "city": "Tulsa, OK"}
    value.update(changes)
    value["sources"] = json.dumps([{"site_code": value["site_code"], "price": value["price"],
                                     "link": value["link"], "listing_id": value["listing_id"],
                                     "fetched_at": "2026-12-14T20:00:00Z", "search_url": "https://www.autotempest.com/results"}])
    return value


class CollectorTests(unittest.TestCase):
    def test_numbers_keep_unknowns_and_units(self):
        self.assertEqual(collector.number("$101,234.50"), 101234.5)
        self.assertEqual(collector.number("0 mi.", mileage=True), 0)
        for value in [None, "Call", "", "25000 km", "1.5 mi.", -1]:
            self.assertIsNone(collector.number(value, mileage=True))
        for value in [0, True, "$1,000/mo", "$35,000 bid", "n/a"]:
            self.assertIsNone(collector.number(value))

    def test_vin_identity(self):
        self.assertTrue(collector.vin_valid("WUA1CBF25MN908603", 2021))
        self.assertTrue(collector.vin_valid("", 1984))
        self.assertFalse(collector.vin_valid("WUA1CBF25MN908603", 2022))
        self.assertFalse(collector.vin_valid("WUA1CBF25MN908604", 2021))
        self.assertFalse(collector.vin_valid("not-a-vin", 2021))

    def test_every_category_has_positive_and_negative_scope(self):
        examples = {
            "audi-rs6": "2021 Audi RS6 Avant",
            "mercedes-g63-amg": "2025 Mercedes-Benz G63 AMG",
            "ford-f250-diesel-2020": "2025 Ford F250 Platinum Diesel 4WD",
            "lamborghini-huracan-sto": "2023 Lamborghini Huracan STO",
            "ferrari-sf90-stradale": "2024 Ferrari SF90 Stradale",
            "mercedes-e63-amg-wagon": "2021 Mercedes-Benz E63 AMG Wagon",
            "mclaren-720s": "2020 McLaren 720S",
            "lexus-gx-550": "2025 Lexus GX 550",
            "mercedes-glc63-amg": "2021 Mercedes-Benz GLC63 AMG",
            "range-rover-sport-p400-p530": "2025 Land Rover Range Rover Sport P530",
            "land-rover-defender-110-2024": "2025 Land Rover Defender 110",
            "lamborghini-urus": "2025 Lamborghini Urus",
            "ferrari-812-all-variants": "2024 Ferrari 812 GTS",
            "mercedes-amg-gt-2-door": "2025 Mercedes-Benz AMG GT 2-Door",
            "ruf-porsche-all-models": "1989 Porsche 911 RUF",
        }
        self.assertEqual(set(examples), collector.SUPPORTED)
        for slug, title in examples.items():
            candidate = row(title=title, mileage=5000)
            self.assertTrue(collector.scope_matches(slug, candidate, "https://www.autotempest.com/results"), slug)
            self.assertFalse(collector.scope_matches(slug, row(title="2025 Toyota Camry"), "https://www.autotempest.com/results"), slug)
            self.assertFalse(collector.scope_matches(slug, {**candidate, "_fuel": "Electric"}, "https://www.autotempest.com/results"), slug)

    def test_scope_catches_trim_body_and_year_leakage(self):
        url = "https://www.autotempest.com/results?minyear=2024"
        self.assertFalse(collector.scope_matches("mercedes-g63-amg", row(title="2023 Mercedes G63"), url))
        self.assertFalse(collector.scope_matches("mercedes-amg-gt-2-door", row(title="2025 Mercedes AMG GT 4-Door Coupe"), url))
        self.assertFalse(collector.scope_matches("range-rover-sport-p400-p530", row(title="2025 Land Rover Range Rover Sport P400e"), url))
        self.assertFalse(collector.scope_matches("ford-f250-diesel-2020", row(title="2025 Ford F250 Platinum Diesel 4WD", mileage=25000), url))
        self.assertFalse(collector.scope_matches("ferrari-sf90-stradale", row(title="2025 Ferrari SF90 Spider"), url))

    def test_merge_keeps_lowest_precise_ask_and_provenance(self):
        a = row(price="$100,000.90", mileage=0)
        b = row(price="$100,000.10", mileage=0, listing_id="second", site_code="second", link="https://second.example/car")
        merged = collector.normalize_rows([a, b])
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["price"], 100000.1)
        self.assertEqual(merged[0]["mileage"], 0)
        self.assertEqual(merged[0]["link"], b["link"])
        self.assertEqual(len(merged[0]["sources"]), 2)
        self.assertEqual(merged[0]["verified_at"], "2026-12-14T20:00:00Z")
        self.assertIsNone(merged[0]["source_observed_at"])

    def test_failed_url_never_marks_partial_result_complete(self):
        tab = {"slug": "audi-rs6", "url": "https://www.autotempest.com/results?a=1 https://www.autotempest.com/results?a=2"}
        success = ([row()], {"complete": True, "errors": []})
        with patch.object(collector, "scrape_search", side_effect=[success, RuntimeError("blocked")]):
            result = collector.collect(tab)
        self.assertEqual(len(result["rows"]), 1)
        self.assertFalse(result["complete"])
        self.assertEqual(len(result["sources"]), 2)
        self.assertIn("blocked", result["warnings"][0])

    def test_bad_vin_and_empty_capture_preserve_last_good(self):
        tab = {"slug": "audi-rs6", "url": "https://www.autotempest.com/results"}
        with patch.object(collector, "scrape_search", return_value=([row(_raw_vin="bad")], {"complete": True, "errors": []})):
            result = collector.collect(tab)
        self.assertFalse(result["complete"])
        self.assertEqual(result["rejected"], 1)
        self.assertEqual(result["rows"], [])


if __name__ == "__main__":
    unittest.main()
