from netauto.health import check_all
from netauto.reporting import (backup_report_rows, build_health_report,
                               failed_interfaces, health_report_rows,
                               write_csv, write_json)


def test_health_rows_and_failed_interfaces(devices):
    results = check_all(devices, mock=True)
    rows = health_report_rows(results)
    assert len(rows) == 4
    failed = failed_interfaces(results)
    assert any(f["interface"] == "Ethernet3" for f in failed)


def test_build_health_report(devices):
    results = check_all(devices, mock=True)
    report = build_health_report(results, [])
    assert report["summary"]["devices_total"] == 4
    assert report["summary"]["devices_critical"] == 1
    assert "Sample data" in report["note"]


def test_write_json_and_csv(tmp_path):
    p = write_json({"a": 1}, tmp_path / "r.json")
    assert p.exists()
    rows = [{"hostname": "core-rtr-01", "status": "ok"}]
    c = write_csv(rows, ["hostname", "status"], tmp_path / "r.csv")
    assert "core-rtr-01" in c.read_text()


def test_backup_rows():
    rows = backup_report_rows([{"hostname": "core-rtr-01", "status": "ok",
                                "path": "backups/x.cfg", "bytes": 10,
                                "timestamp": "2026-12-02_000000"}])
    assert rows[0]["status"] == "ok"
