"""Module 2 — Network device discovery.

Discovers a device's identity, interfaces, software and hardware and
exports the result as JSON/CSV.

Two modes:
* mock=True (default): a built-in MockDevice returns deterministic
  sample facts for every inventory device — no network, no credentials.
* mock=False: Netmiko (and, where available, NAPALM) is used. Netmiko
  is imported lazily inside the function so the package imports cleanly
  without it installed. Credentials come from config.require_credentials().

Mock facts are keyed by hostname and live in MOCK_FACTS below, so tests
and demos are repeatable.
"""
from __future__ import annotations

import csv
import io
import json
import logging
from pathlib import Path

from .config import load_settings, require_credentials
from .inventory import Device, load_inventory
from .utils import get_logger

logger = get_logger(__name__)

MOCK_FACTS = {
    "core-rtr-01": {
        "hostname": "core-rtr-01", "vendor": "cisco", "platform": "cisco_ios",
        "model": "ISR 4331", "os_version": "IOS XE 17.9.4",
        "serial": "SAMPLE-FOC00000001",
        "interfaces": [
            {"name": "GigabitEthernet0/0", "status": "up", "speed": "1G",
             "description": "Uplink to ISP (sample)", "errors_in": 0},
            {"name": "GigabitEthernet0/1", "status": "up", "speed": "10G",
             "description": "Link to core-rtr-02", "errors_in": 2},
            {"name": "GigabitEthernet0/2", "status": "up", "speed": "10G",
             "description": "Link to leaf-sw-01", "errors_in": 0},
        ],
        "cpu_percent": 12, "memory_percent": 38,
    },
    "core-rtr-02": {
        "hostname": "core-rtr-02", "vendor": "cisco", "platform": "cisco_ios",
        "model": "ISR 4331", "os_version": "IOS XE 17.9.4",
        "serial": "SAMPLE-FOC00000002",
        "interfaces": [
            {"name": "GigabitEthernet0/0", "status": "up", "speed": "1G",
             "description": "Uplink to ISP (sample)", "errors_in": 1},
            {"name": "GigabitEthernet0/1", "status": "up", "speed": "10G",
             "description": "Link to core-rtr-01", "errors_in": 0},
            {"name": "GigabitEthernet0/2", "status": "down", "speed": "10G",
             "description": "Link to leaf-sw-02 (admin down, sample)",
             "errors_in": 0},
        ],
        "cpu_percent": 9, "memory_percent": 34,
    },
    "leaf-sw-01": {
        "hostname": "leaf-sw-01", "vendor": "cisco", "platform": "cisco_ios",
        "model": "Catalyst 9300", "os_version": "IOS XE 17.9.4",
        "serial": "SAMPLE-FOC00000003",
        "interfaces": [
            {"name": "GigabitEthernet1/0/1", "status": "up", "speed": "1G",
             "description": "Workstation VLAN 10", "errors_in": 2},
            {"name": "GigabitEthernet1/0/2", "status": "up", "speed": "1G",
             "description": "Printer VLAN 99", "errors_in": 0},
            {"name": "TenGigabitEthernet1/1/1", "status": "up",
             "speed": "10G", "description": "Uplink to core-rtr-01",
             "errors_in": 5},
        ],
        "cpu_percent": 7, "memory_percent": 29,
    },
    "leaf-sw-02": {
        "hostname": "leaf-sw-02", "vendor": "arista", "platform": "arista_eos",
        "model": "vEOS-lab", "os_version": "EOS 4.28.0F",
        "serial": "SAMPLE-EOS00000004",
        "interfaces": [
            {"name": "Ethernet1", "status": "up", "speed": "1G",
             "description": "Server VLAN 20", "errors_in": 0},
            {"name": "Ethernet2", "status": "up", "speed": "10G",
             "description": "Uplink to core-rtr-02", "errors_in": 0},
            {"name": "Ethernet3", "status": "down", "speed": "1G",
             "description": "Spare port", "errors_in": 240},
        ],
        "cpu_percent": 5, "memory_percent": 22,
    },
}


class MockDevice:
    """Deterministic stand-in for a real device (offline, no credentials)."""

    def __init__(self, device: Device):
        self.device = device
        self.facts = MOCK_FACTS[device.hostname]

    def get_facts(self) -> dict:
        return dict(self.facts)

    def get_interfaces(self) -> list[dict]:
        return [dict(i) for i in self.facts["interfaces"]]


def _discover_real(device: Device) -> dict:
    """Real-device path via Netmiko. Only called with mock=False."""
    try:
        from netmiko import ConnectHandler
    except ImportError as exc:
        raise RuntimeError(
            "netmiko is not installed — pip install -r requirements.txt "
            "before using real devices.") from exc
    username, password = require_credentials(load_settings())
    params = {
        "device_type": device.netmiko_device_type(),
        "host": device.management_ip,
        "username": username,
        "password": password,
    }
    logger.info("Connecting to %s (%s)", device.hostname, device.management_ip)
    with ConnectHandler(**params) as conn:
        # NAPALM-style facts, gathered with plain show commands so the
        # same code works on IOS and EOS (command differs per platform).
        if device.platform == "arista_eos":
            version = conn.send_command("show version | json")
            interfaces = conn.send_command("show interfaces status | json")
        else:
            version = conn.send_command("show version")
            interfaces = conn.send_command("show ip interface brief")
    return {"hostname": device.hostname, "vendor": device.vendor,
            "platform": device.platform, "raw_version": version,
            "raw_interfaces": interfaces}


def discover(device: Device, *, mock: bool = True) -> dict:
    """Discover one device. Returns a facts dict; never raises on mock.

    In mock mode an unknown hostname returns a minimal fact set so a
    typo in the inventory is visible instead of crashing the run.
    """
    if mock:
        if device.hostname not in MOCK_FACTS:
            logger.warning("No mock facts for %s — returning minimal facts",
                           device.hostname)
            return {"hostname": device.hostname, "vendor": device.vendor,
                    "platform": device.platform, "model": "unknown",
                    "os_version": "unknown", "serial": "unknown",
                    "interfaces": [], "cpu_percent": None,
                    "memory_percent": None}
        return MockDevice(device).get_facts()
    return _discover_real(device)


def discover_all(devices: list[Device], *, mock: bool = True) -> list[dict]:
    """Discover every device; a failure on one device is logged, not fatal."""
    results = []
    for device in devices:
        try:
            results.append(discover(device, mock=mock))
        except Exception as exc:  # noqa: BLE001 — per-device isolation
            logger.error("Discovery failed for %s: %s", device.hostname, exc)
            results.append({"hostname": device.hostname, "error": str(exc)})
    return results


def export_json(results: list[dict], path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(results, indent=2))
    return p


def export_csv(results: list[dict], path: str | Path) -> Path:
    """One row per interface, with device facts repeated per row."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=[
        "hostname", "vendor", "platform", "model", "os_version",
        "interface", "status", "speed", "description", "errors_in"])
    writer.writeheader()
    for r in results:
        for iface in r.get("interfaces", []):
            writer.writerow({
                "hostname": r.get("hostname"), "vendor": r.get("vendor"),
                "platform": r.get("platform"), "model": r.get("model"),
                "os_version": r.get("os_version"),
                "interface": iface.get("name"), "status": iface.get("status"),
                "speed": iface.get("speed"),
                "description": iface.get("description"),
                "errors_in": iface.get("errors_in", 0)})
    p.write_text(buf.getvalue())
    return p


def main() -> None:
    devices = load_inventory()
    results = discover_all(devices, mock=True)
    export_json(results, "reports/discovery.json")
    export_csv(results, "reports/discovery.csv")
    for r in results:
        print(f"{r['hostname']}: {r.get('model')} / {r.get('os_version')} — "
              f"{len(r.get('interfaces', []))} interfaces")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
