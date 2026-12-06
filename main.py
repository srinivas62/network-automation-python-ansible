#!/usr/bin/env python3
"""CLI entry point — run the whole framework in mock mode (default).

Usage:
    python3 main.py inventory      # list devices from inventory/devices.yml
    python3 main.py discover       # discover all devices -> reports/discovery.*
    python3 main.py backup         # back up all devices -> backups/
    python3 main.py health         # health check all devices
    python3 main.py report         # full report -> reports/health_report.*
    python3 main.py vlan --host leaf-sw-01 --vlan 40 --name GUEST --port GigabitEthernet1/0/5
    python3 main.py all            # inventory + discover + backup + health + report

Real devices: set NETAUTO_MOCK=0 plus NETAUTO_USERNAME / NETAUTO_PASSWORD
and use the Ansible playbooks instead of this CLI for config changes.
"""
import argparse
import sys

from netauto import backup as backup_mod
from netauto import discovery as discovery_mod
from netauto import health as health_mod
from netauto import reporting as reporting_mod
from netauto import vlan as vlan_mod
from netauto.config import load_settings
from netauto.inventory import filter_devices, load_inventory


def cmd_inventory(_args):
    for d in load_inventory():
        print(f"{d.hostname:14} {d.management_ip:14} {d.vendor:7} "
              f"{d.platform:12} {d.role:6} {d.site}")


def cmd_discover(_args):
    results = discovery_mod.discover_all(load_inventory(), mock=True)
    discovery_mod.export_json(results, "reports/discovery.json")
    discovery_mod.export_csv(results, "reports/discovery.csv")
    for r in results:
        print(f"{r['hostname']}: {r.get('model')} — "
              f"{len(r.get('interfaces', []))} interfaces")


def cmd_backup(_args):
    results = backup_mod.backup_all(load_inventory(), mock=True)
    ok = sum(1 for r in results if r["status"] == "ok")
    print(f"Backups: {ok}/{len(results)} succeeded")
    for r in results:
        print(f"  {r['hostname']}: {r['status']} -> {r.get('path')}")


def cmd_health(_args):
    results = health_mod.check_all(load_inventory(), mock=True)
    print(health_mod.summarise(results))
    for r in results:
        print(f"  {r['hostname']}: {r['status']} — "
              f"{'; '.join(r['issues']) or 'healthy'}")


def cmd_report(_args):
    devices = load_inventory()
    health_results = health_mod.check_all(devices, mock=True)
    backup_results = backup_mod.backup_all(devices, mock=True)
    report = reporting_mod.build_health_report(health_results, backup_results)
    reporting_mod.write_json(report, "reports/health_report.json")
    reporting_mod.write_csv(
        reporting_mod.health_report_rows(health_results),
        ["hostname", "status", "reachable", "interfaces_total",
         "interfaces_up", "interfaces_down", "cpu_percent",
         "memory_percent", "issues"],
        "reports/health_report.csv")
    print(f"Report written: reports/health_report.json / .csv — "
          f"{report['summary']['devices_ok']}/{report['summary']['devices_total']} ok")


def cmd_vlan(args):
    devices = filter_devices(load_inventory(), role="leaf")
    target = next((d for d in devices if d.hostname == args.host), None)
    if target is None:
        print(f"Unknown leaf host {args.host!r}; leaf devices: "
              f"{[d.hostname for d in devices]}")
        return 2
    spec = vlan_mod.VlanSpec(vlan_id=args.vlan, name=args.name,
                             ports=(args.port,), mode=args.mode)
    result = vlan_mod.plan(args.host, spec, target.platform)
    print(f"VLAN {args.vlan} ({args.name}) on {args.host}: "
          f"can_apply={result['can_apply']}")
    for issue in result["pre_check_issues"] + result["post_check_issues"]:
        print(f"  ISSUE: {issue}")
    print(result["config"])
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("inventory", "discover", "backup", "health", "report", "all"):
        sub.add_parser(name)
    p_vlan = sub.add_parser("vlan")
    p_vlan.add_argument("--host", required=True)
    p_vlan.add_argument("--vlan", type=int, required=True)
    p_vlan.add_argument("--name", required=True)
    p_vlan.add_argument("--port", required=True)
    p_vlan.add_argument("--mode", default="access", choices=["access", "trunk"])
    args = parser.parse_args(argv)
    load_settings()  # validates env handling; mock mode needs nothing
    if args.command == "all":
        cmd_inventory(args)
        cmd_discover(args)
        cmd_backup(args)
        cmd_health(args)
        cmd_report(args)
        return 0
    return {"inventory": cmd_inventory, "discover": cmd_discover,
            "backup": cmd_backup, "health": cmd_health,
            "report": cmd_report, "vlan": cmd_vlan}[args.command](args) or 0


if __name__ == "__main__":
    sys.exit(main())
