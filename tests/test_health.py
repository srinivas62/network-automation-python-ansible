from netauto.health import check_all, check_device, summarise


def test_healthy_device_is_ok(spine_device):
    result = check_device(spine_device, mock=True)
    assert result["status"] == "ok"
    assert result["interfaces_up"] == 3
    assert result["issues"] == []


def test_ospf_init_is_critical(devices):
    device = next(d for d in devices if d.hostname == "core-rtr-02")
    result = check_device(device, mock=True)
    assert result["status"] == "critical"
    assert any("OSPF" in i for i in result["issues"])
    assert "GigabitEthernet0/2" in result["interfaces_down"]


def test_summary_counts(devices):
    summary = summarise(check_all(devices, mock=True))
    assert summary["devices_total"] == 4
    assert summary["devices_ok"] == 2
    assert summary["devices_critical"] == 1
    assert summary["interfaces_down_total"] == 2
