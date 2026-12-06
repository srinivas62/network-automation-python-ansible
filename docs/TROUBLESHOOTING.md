# Troubleshooting

## `ModuleNotFoundError: No module named 'yaml' / 'jinja2' / 'pytest'`
You skipped the install step. Run:
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

## `InventoryError: duplicate hostname`
Two devices share a hostname or management IP in
`inventory/devices.yml`. Hostnames and IPs must be unique — fix the
duplicate entry.

## `RuntimeError: Real-device mode needs NETAUTO_USERNAME ...`
You set `NETAUTO_MOCK=0` without credentials. Either stay in mock
mode (unset `NETAUTO_MOCK`) or export the variables:
```bash
export NETAUTO_USERNAME=netadmin
export NETAUTO_PASSWORD='...'   # from your vault, never commit it
```

## `netmiko is not installed`
Real-device mode only. `pip install -r requirements.txt` installs
netmiko, napalm and paramiko. Mock mode does not need them.

## VLAN plan says `can_apply=False`
Read the ISSUE lines: either the VLAN already exists on that device
or the port is already in use (mock state in `netauto/vlan.py`).
Pick a free VLAN ID / port, or remove the conflicting config first.

## Ansible: `ansible-playbook: command not found`
Install Ansible in the venv (`pip install ansible-core`) or use the
Python CLI (`python3 main.py ...`) instead — the playbooks are an
orchestration layer, not a requirement for the Python modules.

## Containerlab: FRR nodes do not forward VLAN traffic
Expected — see `lab/containerlab/README.md`. FRR has no switch
data-plane. Validate VLAN logic with `pytest -q` and the mock modules.

## Tests fail after editing a template
Templates use `StrictUndefined` — a missing variable raises instead of
rendering an empty string. Check the template variable names against
`netauto/vlan.py` (`vlan.vlan_id`, `vlan.name`, `vlan.ports`, ...).
