"""Module 1 — Network device inventory.

Loads ``inventory/devices.yml`` (YAML), validates every device, and offers
filtering by role / vendor / platform. The inventory is the single source
of truth for discovery, backup, health and VLAN automation.

Device fields (all required unless noted):
    hostname, management_ip, vendor, device_type, platform, site, role
Optional: asn, os_version, serial (sample values only in this lab).
Supported vendors: cisco (IOS), arista (EOS). Adding a vendor means adding
its ``platform`` string and a Jinja2 template — no code change in the
automation modules.
"""
from __future__ import annotations

import csv
import io
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

REQUIRED_FIELDS = ("hostname", "management_ip", "vendor",
                   "device_type", "platform", "site", "role")
SUPPORTED_VENDORS = {"cisco", "arista"}
# Netmiko device_type values per vendor/platform — used by discovery.py
# when mock=False. Kept here so inventory stays the only place that
# maps a platform to a driver.
NETMIKO_DEVICE_TYPES = {
    "cisco_ios": "cisco_ios",
    "cisco_nxos": "cisco_nxos",
    "arista_eos": "arista_eos",
}


@dataclass
class Device:
    hostname: str
    management_ip: str
    vendor: str
    device_type: str
    platform: str
    site: str
    role: str
    asn: int | None = None
    os_version: str | None = None
    serial: str | None = None
    interfaces: list[dict] = field(default_factory=list)

    def netmiko_device_type(self) -> str:
        """Map platform to a Netmiko driver name (raises for unknown)."""
        try:
            return NETMIKO_DEVICE_TYPES[self.platform]
        except KeyError as exc:
            raise ValueError(
                f"Unsupported platform {self.platform!r} for {self.hostname}; "
                f"supported: {sorted(NETMIKO_DEVICE_TYPES)}") from exc

    def to_dict(self) -> dict:
        return asdict(self)


class InventoryError(ValueError):
    """Raised when inventory YAML is missing fields or is inconsistent."""


def _validate(raw: dict, source: str) -> Device:
    missing = [f for f in REQUIRED_FIELDS if f not in raw or raw[f] in (None, "")]
    if missing:
        raise InventoryError(
            f"{source}: device {raw.get('hostname', '?')} is missing: "
            f"{', '.join(missing)}")
    if raw["vendor"] not in SUPPORTED_VENDORS:
        raise InventoryError(
            f"{source}: {raw['hostname']} vendor {raw['vendor']!r} unsupported; "
            f"use one of {sorted(SUPPORTED_VENDORS)}")
    if raw["platform"] not in NETMIKO_DEVICE_TYPES:
        raise InventoryError(
            f"{source}: {raw['hostname']} platform {raw['platform']!r} "
            f"unsupported; use one of {sorted(NETMIKO_DEVICE_TYPES)}")
    return Device(**{k: raw.get(k) for k in Device.__dataclass_fields__})


def load_inventory(path: str | Path = "inventory/devices.yml") -> list[Device]:
    """Load and validate the YAML inventory. Returns a list of Devices.

    Raises FileNotFoundError if the file is absent and InventoryError on
    duplicate hostnames / IPs or invalid fields.
    """
    data = yaml.safe_load(Path(path).read_text())
    if not isinstance(data, dict) or "devices" not in data:
        raise InventoryError(f"{path}: top-level 'devices:' list is required")
    devices = [_validate(raw, str(path)) for raw in data["devices"]]
    for key in ("hostname", "management_ip"):
        seen = [getattr(d, key) for d in devices]
        if len(seen) != len(set(seen)):
            raise InventoryError(f"{path}: duplicate {key} in inventory")
    return devices


def filter_devices(devices: list[Device], *, role: str | None = None,
                   vendor: str | None = None,
                   platform: str | None = None,
                   site: str | None = None) -> list[Device]:
    """Filter by any combination of role / vendor / platform / site."""
    out = devices
    if role:
        out = [d for d in out if d.role == role]
    if vendor:
        out = [d for d in out if d.vendor == vendor]
    if platform:
        out = [d for d in out if d.platform == platform]
    if site:
        out = [d for d in out if d.site == site]
    return out


def inventory_to_csv(devices: list[Device]) -> str:
    """Render the inventory as CSV text (header + one row per device)."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=[
        "hostname", "management_ip", "vendor", "device_type", "platform",
        "site", "role", "asn", "os_version"])
    writer.writeheader()
    for d in devices:
        writer.writerow({k: getattr(d, k) for k in writer.fieldnames})
    return buf.getvalue()


def inventory_to_json(devices: list[Device]) -> str:
    return json.dumps([d.to_dict() for d in devices], indent=2)
