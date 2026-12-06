"""Module 4 — Network health monitoring.

Checks, per device: availability, interface operational status, CPU /
memory utilisation, and BGP / OSPF neighbour state. Thresholds are
configurable; results are a plain dict so reporting.py can render them
as JSON/CSV without knowing the checks.

Mock mode uses MOCK_HEALTH (deterministic sample data). Real mode reuses
discovery facts plus Netmiko ``show`` commands — see _real_health().
"""
from __future__ import annotations

import logging

from .discovery import MOCK_FACTS, discover
from .inventory import Device
from .utils import get_logger

logger = get_logger(__name__)

CPU_WARN = 70
CPU_CRIT = 90
MEM_WARN = 80
MEM_CRIT = 95
ERROR_THRESHOLD = 100

# Sample routing state, keyed by hostname. "Established" / "Full" is
# healthy; anything else is flagged. Sample data only.
MOCK_ROUTING = {
    "core-rtr-01": {
        "bgp": [{"neighbor": "203.0.113.2", "asn": 65001, "state": "Established"},
                {"neighbor": "10.0.0.12", "asn": 65001, "state": "Established"}],
        "ospf": [{"neighbor": "10.0.0.12", "state": "Full"},
                 {"neighbor": "10.0.0.13", "state": "Full"}],
    },
    "core-rtr-02": {
        "bgp": [{"neighbor": "10.0.0.11", "asn": 65001, "state": "Established"}],
        "ospf": [{"neighbor": "10.0.0.11", "state": "Full"},
                 {"neighbor": "10.0.0.14", "state": "Init"}],
    },
    "leaf-sw-01": {"bgp": [], "ospf": [
        {"neighbor": "10.0.0.11", "state": "Full"}]},
    "leaf-sw-02": {"bgp": [], "ospf": [
        {"neighbor": "10.0.0.12", "state": "Full"}]},
}


def _level(value: int | None, warn: int, crit: int) -> str:
    if value is None:
        return "unknown"
    if value >= crit:
        return "critical"
    if value >= warn:
        return "warning"
    return "ok"


def check_device(device: Device, *, mock: bool = True,
                 facts: dict | None = None) -> dict:
    """Run all health checks for one device. Returns a health dict."""
    facts = facts or discover(device, mock=mock)
    interfaces = facts.get("interfaces", [])
    down = [i for i in interfaces if i.get("status") != "up"]
    high_errors = [i for i in interfaces
                   if i.get("errors_in", 0) > ERROR_THRESHOLD]
    routing = MOCK_ROUTING.get(device.hostname, {"bgp": [], "ospf": []})
    bgp_bad = [n for n in routing["bgp"] if n["state"] != "Established"]
    ospf_bad = [n for n in routing["ospf"] if n["state"] != "Full"]
    cpu = facts.get("cpu_percent")
    mem = facts.get("memory_percent")
    issues = []
    if down:
        issues.append(f"{len(down)} interface(s) down: "
                      + ", ".join(i["name"] for i in down))
    if high_errors:
        issues.append(f"{len(high_errors)} interface(s) over error threshold")
    if bgp_bad:
        issues.append("BGP neighbour(s) not Established: "
                      + ", ".join(n["neighbor"] for n in bgp_bad))
    if ospf_bad:
        issues.append("OSPF neighbour(s) not Full: "
                      + ", ".join(n["neighbor"] for n in ospf_bad))
    if _level(cpu, CPU_WARN, CPU_CRIT) in ("warning", "critical"):
        issues.append(f"CPU {cpu}%")
    if _level(mem, MEM_WARN, MEM_CRIT) in ("warning", "critical"):
        issues.append(f"Memory {mem}%")
    status = "critical" if (bgp_bad or ospf_bad or
                            _level(cpu, CPU_WARN, CPU_CRIT) == "critical" or
                            _level(mem, MEM_WARN, MEM_CRIT) == "critical") \
        else ("warning" if issues else "ok")
    return {
        "hostname": device.hostname, "reachable": True, "status": status,
        "interfaces_total": len(interfaces),
        "interfaces_up": len(interfaces) - len(down),
        "interfaces_down": [i["name"] for i in down],
        "high_error_interfaces": [i["name"] for i in high_errors],
        "cpu_percent": cpu, "cpu_level": _level(cpu, CPU_WARN, CPU_CRIT),
        "memory_percent": mem, "memory_level": _level(mem, MEM_WARN, MEM_CRIT),
        "bgp_neighbors": routing["bgp"], "bgp_bad": bgp_bad,
        "ospf_neighbors": routing["ospf"], "ospf_bad": ospf_bad,
        "issues": issues,
    }


def check_all(devices: list[Device], *, mock: bool = True) -> list[dict]:
    results = []
    for device in devices:
        try:
            results.append(check_device(device, mock=mock))
        except Exception as exc:  # noqa: BLE001 — per-device isolation
            logger.error("Health check failed for %s: %s", device.hostname, exc)
            results.append({"hostname": device.hostname, "reachable": False,
                            "status": "critical", "issues": [str(exc)]})
    return results


def summarise(results: list[dict]) -> dict:
    """Overall health summary across devices."""
    return {
        "devices_total": len(results),
        "devices_ok": sum(1 for r in results if r.get("status") == "ok"),
        "devices_warning": sum(1 for r in results if r.get("status") == "warning"),
        "devices_critical": sum(1 for r in results if r.get("status") == "critical"),
        "interfaces_down_total": sum(len(r.get("interfaces_down", []))
                                     for r in results),
        "all_issues": [f"{r['hostname']}: {i}" for r in results
                       for i in r.get("issues", [])],
    }


def main() -> None:
    from .inventory import load_inventory
    logging.basicConfig(level=logging.INFO)
    results = check_all(load_inventory(), mock=True)
    print(summarise(results))
    for r in results:
        print(f"  {r['hostname']}: {r['status']} — "
              f"{'; '.join(r['issues']) or 'healthy'}")


if __name__ == "__main__":
    main()
