#!/usr/bin/env python3
"""
config_backup.py — Network device config backup (sample/mock data)

Backs up a running config for each device in devices.csv and writes a
timestamped file under backups/<hostname>_<date>.cfg.

IMPORTANT: This lab uses SAMPLE data only. It does not connect to any real
device, and it contains no real credentials, hostnames, or passwords.
To use it against real devices, replace load_sample_config() with a
Netmiko/Paramiko connection (see README) and supply credentials via
environment variables — never commit them.
"""
import csv
import os
from datetime import date
from pathlib import Path

SAMPLE_CONFIGS = {
    "core-sw-01": (
        "hostname core-sw-01\n"
        "interface GigabitEthernet0/0\n"
        " description Uplink to Router\n"
        " switchport mode trunk\n"
        "interface Vlan10\n"
        " ip address 10.0.10.1 255.255.255.0\n"
        "router ospf 1\n"
        " network 10.0.0.0 0.0.255.255 area 0\n"
    ),
    "edge-rtr-01": (
        "hostname edge-rtr-01\n"
        "interface GigabitEthernet0/0\n"
        " ip address 203.0.113.1 255.255.255.252\n"
        "router bgp 65001\n"
        " neighbor 203.0.113.2 remote-as 65002\n"
    ),
}


def load_devices(csv_path="devices.csv"):
    """Read devices from CSV. Columns: hostname, ip, vendor, model."""
    devices = []
    with open(csv_path, newline="") as f:
        for row in csv.DictReader(f):
            devices.append(row)
    return devices


def load_sample_config(hostname):
    """Return sample config text for a host (mock — no device connection)."""
    return SAMPLE_CONFIGS.get(hostname, f"hostname {hostname}\n! sample config\n")


def backup_device(device, out_dir="backups"):
    """Write one timestamped backup file; return its path."""
    hostname = device["hostname"]
    today = date.today().isoformat()
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    path = Path(out_dir) / f"{hostname}_{today}.cfg"
    path.write_text(load_sample_config(hostname))
    return path


def main():
    devices = load_devices()
    print(f"Backing up {len(devices)} device(s)...")
    for device in devices:
        path = backup_device(device)
        print(f"  {device['hostname']} ({device['ip']}) -> {path}")
    print("Done. Check the backups/ folder.")


if __name__ == "__main__":
    main()
