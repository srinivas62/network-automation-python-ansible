from netauto.discovery import MockDevice, discover, discover_all, export_csv, export_json


def test_mock_discovery_returns_facts(spine_device):
    facts = discover(spine_device, mock=True)
    assert facts["hostname"] == "core-rtr-01"
    assert facts["model"] == "ISR 4331"
    assert len(facts["interfaces"]) == 3


def test_mock_device_class(leaf_device):
    dev = MockDevice(leaf_device)
    assert dev.get_facts()["os_version"] == "IOS XE 17.9.4"
    assert len(dev.get_interfaces()) == 3


def test_discover_all_isolates_failures(devices):
    results = discover_all(devices, mock=True)
    assert len(results) == 4
    assert all("hostname" in r for r in results)


def test_export_json_and_csv(devices, tmp_path):
    results = discover_all(devices, mock=True)
    jp = export_json(results, tmp_path / "d.json")
    cp = export_csv(results, tmp_path / "d.csv")
    assert jp.exists() and cp.exists()
    assert "core-rtr-01" in jp.read_text()
    assert cp.read_text().splitlines()[0].startswith("hostname,vendor")
