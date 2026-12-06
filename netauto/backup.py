"""Module 3 — Automated configuration backup.

For each device: retrieve the running config, write a timestamped file
``backups/<hostname>_<YYYY-MM-DD_HHMMSS>.cfg``, log the outcome.
Connection failures are recorded per device (status="failed") instead of
aborting the whole run — a nightly backup job must report, not crash.

Mock mode uses SAMPLE_CONFIGS (Cisco IOS-style text). Real mode uses
Netmiko ``show running-config`` / EOS ``show running-config``.
"""
from __future__ import annotations

import logging
from pathlib import Path

from .config import load_settings, require_credentials
from .inventory import Device
from .utils import ensure_dir, get_logger, timestamp

logger = get_logger(__name__)

SAMPLE_CONFIGS = {
    "core-rtr-01": (
        "hostname core-rtr-01\n"
        "interface GigabitEthernet0/0\n"
        " description Uplink to ISP (sample)\n"
        " ip address 203.0.113.1 255.255.255.252\n"
        "interface GigabitEthernet0/1\n"
        " description Link to core-rtr-02\n"
        "router ospf 1\n"
        " network 10.0.0.0 0.0.255.255 area 0\n"
        "router bgp 65001\n"
        " neighbor 203.0.113.2 remote-as 65001\n"
        " neighbor 10.0.0.12 remote-as 65001\n"
        "! end of sample running-config\n"),
    "core-rtr-02": (
        "hostname core-rtr-02\n"
        "interface GigabitEthernet0/0\n"
        " description Uplink to ISP (sample)\n"
        " ip address 203.0.113.5 255.255.255.252\n"
        "router ospf 1\n"
        " network 10.0.0.0 0.0.255.255 area 0\n"
        "router bgp 65001\n"
        " neighbor 10.0.0.11 remote-as 65001\n"
        "! end of sample running-config\n"),
    "leaf-sw-01": (
        "hostname leaf-sw-01\n"
        "vlan 10\n"
        " name USERS\n"
        "vlan 20\n"
        " name SERVERS\n"
        "interface GigabitEthernet1/0/1\n"
        " switchport mode access\n"
        " switchport access vlan 10\n"
        "interface TenGigabitEthernet1/1/1\n"
        " switchport mode trunk\n"
        " switchport trunk allowed vlan 10,20,30\n"
        "! end of sample running-config\n"),
    "leaf-sw-02": (
        "hostname leaf-sw-02\n"
        "vlan 10\n"
        "   name USERS\n"
        "vlan 20\n"
        "   name SERVERS\n"
        "interface Ethernet1\n"
        "   switchport mode access\n"
        "   switchport access vlan 20\n"
        "interface Ethernet2\n"
        "   switchport mode trunk\n"
        "   switchport trunk allowed vlan 10,20,30\n"
        "! end of sample running-config\n"),
}


def _sample_config(hostname: str) -> str:
    return SAMPLE_CONFIGS.get(
        hostname, f"hostname {hostname}\n! sample running-config\n")


def _real_config(device: Device) -> str:
    try:
        from netmiko import ConnectHandler
    except ImportError as exc:
        raise RuntimeError(
            "netmiko is not installed — pip install -r requirements.txt") from exc
    username, password = require_credentials(load_settings())
    with ConnectHandler(device_type=device.netmiko_device_type(),
                        host=device.management_ip, username=username,
                        password=password) as conn:
        return conn.send_command("show running-config")


def backup_device(device: Device, out_dir: str | Path = "backups",
                  *, mock: bool = True) -> dict:
    """Back up one device. Returns a status dict (never raises)."""
    out = ensure_dir(out_dir)
    ts = timestamp()
    path = out / f"{device.hostname}_{ts}.cfg"
    try:
        config = _sample_config(device.hostname) if mock else _real_config(device)
        path.write_text(config)
        logger.info("Backed up %s -> %s (%d bytes)",
                    device.hostname, path, len(config))
        return {"hostname": device.hostname, "status": "ok",
                "path": str(path), "bytes": len(config), "timestamp": ts}
    except Exception as exc:  # noqa: BLE001 — failure is data, not a crash
        logger.error("Backup failed for %s: %s", device.hostname, exc)
        return {"hostname": device.hostname, "status": "failed",
                "path": None, "error": str(exc), "timestamp": ts}


def backup_all(devices: list[Device], out_dir: str | Path = "backups",
               *, mock: bool = True) -> list[dict]:
    return [backup_device(d, out_dir, mock=mock) for d in devices]


def main() -> None:
    from .inventory import load_inventory
    logging.basicConfig(level=logging.INFO)
    results = backup_all(load_inventory(), mock=True)
    ok = sum(1 for r in results if r["status"] == "ok")
    print(f"Backups: {ok}/{len(results)} succeeded")
    for r in results:
        print(f"  {r['hostname']}: {r['status']} -> {r.get('path')}")


if __name__ == "__main__":
    main()
