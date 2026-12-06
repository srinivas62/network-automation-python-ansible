from netauto.backup import SAMPLE_CONFIGS, backup_all, backup_device


def test_backup_writes_timestamped_file(leaf_device, tmp_path):
    result = backup_device(leaf_device, tmp_path, mock=True)
    assert result["status"] == "ok"
    assert result["path"].endswith(".cfg")
    content = open(result["path"]).read()
    assert "hostname leaf-sw-01" in content
    assert "vlan 10" in content


def test_backup_all_four_devices(devices, tmp_path):
    results = backup_all(devices, tmp_path, mock=True)
    assert len(results) == 4
    assert all(r["status"] == "ok" for r in results)


def test_sample_configs_cover_inventory(devices):
    for d in devices:
        assert d.hostname in SAMPLE_CONFIGS


def test_backup_failure_is_reported_not_raised(devices, tmp_path, monkeypatch):
    import netauto.backup as b
    monkeypatch.setattr(b, "_sample_config", lambda h: (_ for _ in ()).throw(RuntimeError("boom")))
    result = backup_device(devices[0], tmp_path, mock=True)
    assert result["status"] == "failed"
    assert "boom" in result["error"]
