#!/usr/bin/env python3
"""
vlan_audit.py — VLAN audit from sample/mock interface data

Reads sample interface data (see data/sample_interfaces.json), flags:
  * access ports in an unexpected VLAN
  * trunk ports carrying VLANs they should not
  * ports with no description

Run:  python3 vlan_audit.py
Output: printed table + a short summary. No device connection, no credentials.
"""
import json
from pathlib import Path

# Policy for this lab — change it to match your own standard.
EXPECTED_ACCESS_VLAN = 10
ALLOWED_TRUNK_VLANS = {10, 20, 30}


def load_interfaces(path="data/sample_interfaces.json"):
    return json.loads(Path(path).read_text())


def audit(interfaces):
    findings = []
    for iface in interfaces:
        name = iface.get("interface", "?")
        mode = iface.get("mode", "?")
        vlan = iface.get("vlan")
        trunk_vlans = set(iface.get("trunk_vlans", []))
        desc = iface.get("description", "")

        if not desc:
            findings.append((name, "WARN", "No description"))
        if mode == "access" and vlan != EXPECTED_ACCESS_VLAN:
            findings.append(
                (name, "FAIL", f"Access port in VLAN {vlan}, expected {EXPECTED_ACCESS_VLAN}")
            )
        if mode == "trunk":
            unexpected = trunk_vlans - ALLOWED_TRUNK_VLANS
            if unexpected:
                findings.append(
                    (name, "FAIL", f"Trunk carries unexpected VLANs: {sorted(unexpected)}")
                )
    return findings


def main():
    interfaces = load_interfaces()
    findings = audit(interfaces)
    print(f"{'Interface':<22}{'Result':<8}Finding")
    print("-" * 70)
    for name, result, msg in findings:
        print(f"{name:<22}{result:<8}{msg}")
    print("-" * 70)
    fails = sum(1 for _, r, _ in findings if r == "FAIL")
    warns = sum(1 for _, r, _ in findings if r == "WARN")
    print(f"Audited {len(interfaces)} interfaces: {fails} FAIL, {warns} WARN")
    if fails == 0:
        print("No VLAN policy failures.")


if __name__ == "__main__":
    main()
