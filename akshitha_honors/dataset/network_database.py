import ipaddress
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Collection, Dict, List, Mapping


DEFAULT_DATABASE_PATH = Path(__file__).with_name("network_monitor.db")
RULE_TYPES = {"blacklist", "whitelist"}


class NetworkDatabase:
    """Persist IP rules and live traffic predictions in SQLite."""

    def __init__(self, database_path: Path = DEFAULT_DATABASE_PATH):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                connection.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS ip_rules (
                        id INTEGER PRIMARY KEY,
                        rule_type TEXT NOT NULL
                            CHECK (rule_type IN ('blacklist', 'whitelist')),
                        ip_address TEXT NOT NULL,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE (rule_type, ip_address)
                    );

                    CREATE TABLE IF NOT EXISTS traffic_predictions (
                        id INTEGER PRIMARY KEY,
                        timestamp TEXT NOT NULL,
                        source_ip TEXT NOT NULL,
                        destination_ip TEXT NOT NULL,
                        protocol TEXT NOT NULL,
                        is_anomaly INTEGER NOT NULL,
                        service_type TEXT NOT NULL,
                        risk_score REAL NOT NULL,
                        traffic_score REAL NOT NULL,
                        resource_score REAL NOT NULL,
                        connection_score REAL NOT NULL
                    );
                    """
                )

    @staticmethod
    def _normalize_rule(rule_type: str, ip_address: str) -> tuple[str, str]:
        if rule_type not in RULE_TYPES:
            raise ValueError("Rule type must be 'blacklist' or 'whitelist'.")
        try:
            normalized_ip = str(ipaddress.ip_address(ip_address.strip()))
        except ValueError as error:
            raise ValueError("Enter a valid IPv4 or IPv6 address.") from error
        return rule_type, normalized_ip

    def get_ip_rules(self) -> Dict[str, List[str]]:
        rules = {"blacklist": [], "whitelist": []}
        with closing(sqlite3.connect(self.database_path)) as connection:
            rows = connection.execute(
                "SELECT rule_type, ip_address FROM ip_rules ORDER BY ip_address"
            ).fetchall()
        for rule_type, ip_address in rows:
            rules[rule_type].append(ip_address)
        return rules

    def add_ip_rule(self, rule_type: str, ip_address: str) -> bool:
        rule_type, ip_address = self._normalize_rule(rule_type, ip_address)
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                cursor = connection.execute(
                    "INSERT OR IGNORE INTO ip_rules (rule_type, ip_address) VALUES (?, ?)",
                    (rule_type, ip_address),
                )
                return cursor.rowcount == 1

    def remove_ip_rule(self, rule_type: str, ip_address: str) -> bool:
        rule_type, ip_address = self._normalize_rule(rule_type, ip_address)
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                cursor = connection.execute(
                    "DELETE FROM ip_rules WHERE rule_type = ? AND ip_address = ?",
                    (rule_type, ip_address),
                )
                return cursor.rowcount == 1

    def record_prediction(self, prediction: Mapping[str, object]) -> None:
        with closing(sqlite3.connect(self.database_path)) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO traffic_predictions (
                        timestamp, source_ip, destination_ip, protocol, is_anomaly,
                        service_type, risk_score, traffic_score, resource_score,
                        connection_score
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        prediction["timestamp"],
                        prediction["source_ip"],
                        prediction["destination_ip"],
                        prediction["protocol"],
                        prediction["is_anomaly"],
                        prediction["service_type"],
                        prediction["risk_score"],
                        prediction["traffic_score"],
                        prediction["resource_score"],
                        prediction["connection_score"],
                    ),
                )


def should_monitor_flow(
    source_ip: str,
    destination_ip: str,
    rules: Mapping[str, Collection[str]],
) -> bool:
    """Apply deny-first IP filtering; an empty allow list permits other flows."""
    endpoints = {source_ip, destination_ip}
    if endpoints.intersection(rules["blacklist"]):
        return False
    allowed_ips = rules["whitelist"]
    return not allowed_ips or bool(endpoints.intersection(allowed_ips))
