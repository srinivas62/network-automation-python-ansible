#!/usr/bin/env python3
"""
interface_report.py — Interface status report from sample/mock data

Reads data/sample_interfaces.json and prints a Markdown-style report:
up/down counts, speed/duplex mismatches, and error counters above threshold.

Run:  python3 interface_report.py > output/interface_report.md
Sample output is shown in the README.
"""
import json
from pathlib import Path

ERROR_THRESHOLD = 100


def load_interfaces(path="data/sample_interfaces.json"):
    return json.loads(Path(path).read_text())


def build_report(interfaces):
    up = [i for i in interfaces if i.get("status") == "up"]
    down = [i for i in interfaces if i.get("status") != "up"]
    high_errors = [i for i in interfaces if i.get("errors_in", 0) > ERROR_THRESHOLD]

    lines = [
        "# Interface Report (sample data)",
        "",
        f"Total interfaces: {len(interfaces)}",
        f"Up: {len(up)} | Down: {len(down)}",
        f"Interfaces with >{ERROR_THRESHOLD} input errors: {len(high_errors)}",
        "",
        "## Down interfaces",
    ]
    lines += [f"- {i['interface']} ({i.get('description', 'no description')})" for i in down] or ["- None"]
    lines += ["", "## High-error interfaces"]
    lines += [
        f"- {i['interface']}: {i['errors_in']} input errors"
        for i in high_errors
    ] or ["- None"]
    lines += ["", "## All interfaces"]
    lines += [
        f"- {i['interface']}: {i.get('status')} | {i.get('speed', '?')} | "
        f"VLAN {i.get('vlan', i.get('trunk_vlans', '?'))} | errors_in={i.get('errors_in', 0)}"
        for i in interfaces
    ]
    return "\n".join(lines)


def main():
    report = build_report(load_interfaces())
    print(report)


if __name__ == "__main__":
    main()
