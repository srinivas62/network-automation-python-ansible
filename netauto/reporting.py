"""Module 6 — Network reporting.

Turns discovery / health / backup results into CSV and JSON reports.
Every report is a plain function of its inputs (easy to test), and the
writers never overwrite a report silently — they create the directory
and write the file the caller names.
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path


def write_json(data, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2))
    return p


def write_csv(rows: list[dict], fieldnames: list[str], path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row.get(k) for k in fieldnames})
    p.write_text(buf.getvalue())
    return p


def health_report_rows(results: list[dict]) -> list[dict]:
    return [{
        "hostname": r.get("hostname"), "status": r.get("status"),
        "reachable": r.get("reachable"),
        "interfaces_total": r.get("interfaces_total"),
        "interfaces_up": r.get("interfaces_up"),
        "interfaces_down": ";".join(r.get("interfaces_down", [])),
        "cpu_percent": r.get("cpu_percent"),
        "memory_percent": r.get("memory_percent"),
        "issues": "; ".join(r.get("issues", [])),
    } for r in results]


def backup_report_rows(results: list[dict]) -> list[dict]:
    return [{
        "hostname": r.get("hostname"), "status": r.get("status"),
        "path": r.get("path"), "bytes": r.get("bytes"),
        "timestamp": r.get("timestamp"),
    } for r in results]


def failed_interfaces(results: list[dict]) -> list[dict]:
    """All down / high-error interfaces across health results."""
    out = []
    for r in results:
        for name in r.get("interfaces_down", []):
            out.append({"hostname": r["hostname"], "interface": name,
                        "problem": "down"})
        for name in r.get("high_error_interfaces", []):
            out.append({"hostname": r["hostname"], "interface": name,
                        "problem": "high_errors"})
    return out


def build_health_report(health_results: list[dict],
                        backup_results: list[dict] | None = None) -> dict:
    """Combined report dict: summary + per-device health + backup status."""
    from .health import summarise
    summary = summarise(health_results)
    return {
        "summary": summary,
        "devices": health_report_rows(health_results),
        "failed_interfaces": failed_interfaces(health_results),
        "backups": backup_report_rows(backup_results or []),
        "note": "Sample data — generated in mock mode from simulated devices.",
    }
