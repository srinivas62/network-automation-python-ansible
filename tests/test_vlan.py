import pytest
from netauto.vlan import (VlanSpec, plan, post_checks, pre_checks,
                          render_interface_config, render_vlan_config)


def test_render_ios_vlan():
    spec = VlanSpec(vlan_id=40, name="GUEST", ports=("GigabitEthernet1/0/5",))
    out = render_vlan_config(spec, "cisco_ios")
    assert "vlan 40" in out and "GUEST" in out
    # Ports are rendered by render_interface_config, not the VLAN block.
    iface = render_interface_config(spec, "cisco_ios")
    assert "GigabitEthernet1/0/5" in iface
    assert "switchport access vlan 40" in iface


def test_render_eos_vlan_uses_eos_syntax():
    spec = VlanSpec(vlan_id=40, name="GUEST", ports=("Ethernet5",))
    out = render_vlan_config(spec, "arista_eos")
    assert "vlan 40" in out and "Ethernet5" in out
    assert "switchport access vlan 40" in out


def test_vlan_1_is_rejected():
    with pytest.raises(ValueError):
        VlanSpec(vlan_id=1, name="DEFAULT").validate()


def test_vlan_out_of_range_rejected():
    with pytest.raises(ValueError):
        VlanSpec(vlan_id=5000, name="BAD").validate()


def test_pre_checks_catch_existing_vlan():
    spec = VlanSpec(vlan_id=10, name="USERS", ports=("GigabitEthernet1/0/9",))
    issues = pre_checks("leaf-sw-01", spec)
    assert any("already exists" in i for i in issues)


def test_pre_checks_catch_busy_port():
    spec = VlanSpec(vlan_id=40, name="GUEST", ports=("GigabitEthernet1/0/1",))
    issues = pre_checks("leaf-sw-01", spec)
    assert any("already in use" in i for i in issues)


def test_plan_can_apply_for_new_vlan():
    spec = VlanSpec(vlan_id=40, name="GUEST", ports=("GigabitEthernet1/0/5",))
    result = plan("leaf-sw-01", spec, "cisco_ios")
    assert result["can_apply"] is True
    assert result["post_check_issues"] == []


def test_post_checks_catch_missing_name():
    assert post_checks("vlan 40\n name WRONG\n", VlanSpec(40, "GUEST"))
