"""Module 5 — VLAN configuration automation.

Renders VLAN / interface configuration from Jinja2 templates, with
safe pre-checks and post-checks and a dry-run plan. Nothing here pushes
config to a device by itself — the Ansible playbooks in ansible/
apply the rendered config (with --check for dry-run), and this module
is what the playbooks and tests exercise.

VLAN rules enforced:
* VLAN ID 1–4094 (1 is the default VLAN — never provisioned by automation)
* access ports carry exactly one VLAN; trunk ports carry a list
* pre-check: VLAN must not already exist on the device (mock state),
  port must not already be in use for a conflicting mode
* post-check: rendered config must contain the VLAN and the port lines
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"

# Mock "current state" of each device, used by pre-checks in mock mode.
# In real use the Ansible playbook gathers this from the device first.
MOCK_VLAN_STATE = {
    "leaf-sw-01": {"vlans": {1, 10, 20, 30}, "ports_in_use": {"GigabitEthernet1/0/1"}},
    "leaf-sw-02": {"vlans": {1, 10, 20, 30}, "ports_in_use": {"Ethernet1"}},
    "core-rtr-01": {"vlans": {1}, "ports_in_use": set()},
    "core-rtr-02": {"vlans": {1}, "ports_in_use": set()},
}


@dataclass(frozen=True)
class VlanSpec:
    vlan_id: int
    name: str
    ports: tuple[str, ...] = ()
    mode: str = "access"          # "access" or "trunk"
    trunk_vlans: tuple[int, ...] = ()

    def validate(self) -> None:
        if not 1 <= self.vlan_id <= 4094:
            raise ValueError(f"VLAN {self.vlan_id} out of range 1-4094")
        if self.vlan_id == 1:
            raise ValueError("VLAN 1 is the default VLAN — do not provision it")
        if self.mode not in ("access", "trunk"):
            raise ValueError(f"mode must be access|trunk, got {self.mode!r}")
        if self.mode == "access" and len(self.ports) > 1:
            raise ValueError("An access-port spec covers one port; "
                             "use one VlanSpec per access port")
        if not self.name.replace("_", "").replace("-", "").isalnum():
            raise ValueError(f"VLAN name {self.name!r} must be alphanumeric "
                             "(underscores/hyphens allowed)")


def _env() -> Environment:
    return Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)),
                       undefined=StrictUndefined, trim_blocks=True,
                       lstrip_blocks=True)


def render_vlan_config(spec: VlanSpec, platform: str = "cisco_ios") -> str:
    """Render config for a VLAN spec. platform: cisco_ios | arista_eos."""
    spec.validate()
    template_name = ("eos_vlan.j2" if platform == "arista_eos"
                     else "ios_vlan.j2")
    template = _env().get_template(template_name)
    return template.render(vlan=spec)


def render_interface_config(spec: VlanSpec, platform: str = "cisco_ios") -> str:
    spec.validate()
    template = _env().get_template("ios_interface.j2")
    return template.render(vlan=spec, platform=platform)


def pre_checks(hostname: str, spec: VlanSpec) -> list[str]:
    """Safe pre-checks against mock current state. Returns issue list."""
    spec.validate()
    state = MOCK_VLAN_STATE.get(hostname, {"vlans": set(), "ports_in_use": set()})
    issues = []
    if spec.vlan_id in state["vlans"]:
        issues.append(f"VLAN {spec.vlan_id} already exists on {hostname}")
    for port in spec.ports:
        if port in state["ports_in_use"]:
            issues.append(f"Port {port} is already in use on {hostname}")
    return issues


def post_checks(rendered: str, spec: VlanSpec) -> list[str]:
    """Validate rendered config contains what was requested."""
    issues = []
    if f"vlan {spec.vlan_id}" not in rendered.lower() and \
            f"vlan {spec.vlan_id}" not in rendered:
        issues.append(f"Rendered config is missing vlan {spec.vlan_id}")
    if spec.name not in rendered:
        issues.append(f"Rendered config is missing VLAN name {spec.name}")
    for port in spec.ports:
        if port not in rendered:
            issues.append(f"Rendered config is missing port {port}")
    return issues


def plan(hostname: str, spec: VlanSpec,
         platform: str = "cisco_ios") -> dict:
    """Dry-run plan: pre-checks + rendered config + post-checks.

    Returns a dict with ``can_apply`` (bool), ``pre_check_issues``,
    ``post_check_issues`` and ``config``. Nothing is applied.
    """
    pre = pre_checks(hostname, spec)
    config = render_vlan_config(spec, platform)
    if spec.ports:
        config += "\n" + render_interface_config(spec, platform)
    post = post_checks(config, spec)
    return {"hostname": hostname, "vlan_id": spec.vlan_id,
            "can_apply": not pre and not post,
            "pre_check_issues": pre, "post_check_issues": post,
            "config": config}
