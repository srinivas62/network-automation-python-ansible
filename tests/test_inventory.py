import pytest
from netauto.inventory import (InventoryError, filter_devices, inventory_to_csv,
                               inventory_to_json, load_inventory)


def test_loads_four_devices(devices):
    assert len(devices) == 4
    assert {d.hostname for d in devices} == {
        "core-rtr-01", "core-rtr-02", "leaf-sw-01", "leaf-sw-02"}


def test_filter_by_role(devices):
    assert len(filter_devices(devices, role="spine")) == 2
    assert len(filter_devices(devices, role="leaf")) == 2


def test_filter_by_vendor(devices):
    assert [d.hostname for d in filter_devices(devices, vendor="arista")] == ["leaf-sw-02"]
    assert len(filter_devices(devices, vendor="cisco")) == 3


def test_netmiko_device_types(devices):
    assert next(d for d in devices if d.hostname == "leaf-sw-02").netmiko_device_type() == "arista_eos"
    assert next(d for d in devices if d.hostname == "core-rtr-01").netmiko_device_type() == "cisco_ios"


def test_csv_and_json_round_trip(devices):
    csv_text = inventory_to_csv(devices)
    assert csv_text.splitlines()[0].startswith("hostname,management_ip")
    assert "core-rtr-01" in csv_text
    assert len(__import__("json").loads(inventory_to_json(devices))) == 4


def test_missing_field_rejected(tmp_path):
    bad = tmp_path / "bad.yml"
    bad.write_text("devices:\n  - hostname: x\n")
    with pytest.raises(InventoryError):
        load_inventory(bad)


def test_duplicate_hostname_rejected(tmp_path, inventory_path):
    import yaml
    data = yaml.safe_load(inventory_path.read_text())
    data["devices"].append(dict(data["devices"][0]))
    dup = tmp_path / "dup.yml"
    dup.write_text(yaml.safe_dump(data))
    with pytest.raises(InventoryError):
        load_inventory(dup)
