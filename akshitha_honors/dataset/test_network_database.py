import tempfile
import unittest
from contextlib import closing
from pathlib import Path
import sqlite3

from network_database import NetworkDatabase, should_monitor_flow


class NetworkDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_directory.name) / "network_monitor.db"
        self.database = NetworkDatabase(self.database_path)

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_ip_rules_are_validated_normalized_and_persistent(self):
        self.assertTrue(self.database.add_ip_rule("blacklist", " 2001:0db8::1 "))
        self.assertFalse(self.database.add_ip_rule("blacklist", "2001:db8::1"))
        self.assertEqual(
            self.database.get_ip_rules(),
            {"blacklist": ["2001:db8::1"], "whitelist": []},
        )

        reopened_database = NetworkDatabase(self.database_path)
        self.assertEqual(reopened_database.get_ip_rules(), self.database.get_ip_rules())
        self.assertTrue(reopened_database.remove_ip_rule("blacklist", "2001:db8::1"))
        self.assertEqual(reopened_database.get_ip_rules()["blacklist"], [])

    def test_invalid_ip_and_rule_type_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "valid IPv4 or IPv6"):
            self.database.add_ip_rule("whitelist", "not-an-ip")
        with self.assertRaisesRegex(ValueError, "Rule type"):
            self.database.add_ip_rule("allow", "192.0.2.1")

    def test_blacklist_overrides_whitelist_and_allow_list_filters_flows(self):
        rules = {"blacklist": {"192.0.2.9"}, "whitelist": {"192.0.2.1"}}
        self.assertTrue(should_monitor_flow("192.0.2.1", "198.51.100.4", rules))
        self.assertFalse(should_monitor_flow("192.0.2.9", "192.0.2.1", rules))
        self.assertFalse(should_monitor_flow("198.51.100.4", "203.0.113.8", rules))
        self.assertTrue(
            should_monitor_flow(
                "198.51.100.4",
                "203.0.113.8",
                {"blacklist": set(), "whitelist": set()},
            )
        )

    def test_predictions_are_persisted(self):
        self.database.record_prediction(
            {
                "timestamp": "2026-11-15 12:00:00",
                "source_ip": "192.0.2.1",
                "destination_ip": "198.51.100.4",
                "protocol": "6",
                "is_anomaly": 1,
                "service_type": "http",
                "risk_score": 0.75,
                "traffic_score": 0.5,
                "resource_score": 0.8,
                "connection_score": 0.95,
            }
        )
        with closing(sqlite3.connect(self.database_path)) as connection:
            row = connection.execute(
                "SELECT source_ip, destination_ip, is_anomaly FROM traffic_predictions"
            ).fetchone()
        self.assertEqual(row, ("192.0.2.1", "198.51.100.4", 1))


if __name__ == "__main__":
    unittest.main()
