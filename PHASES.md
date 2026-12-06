# Development phases

Built in phases, as specified in the project brief. Each phase was
implemented and tested before the next began. All testing was done in
mock mode on simulated data — no real devices, no network traffic.

## Phase 1 — Foundation: inventory, discovery, CLI

Objective: a validated YAML inventory and a discovery module that
works offline.

Built:
- `netauto/inventory.py` — load/validate/filter, Netmiko driver mapping
- `netauto/discovery.py` — MockDevice + real Netmiko path (lazy import)
- `netauto/config.py`, `netauto/utils.py` — env-var credentials, logging
- `inventory/devices.yml` — 2 spine routers + 2 leaf switches
  (Cisco IOS x3, Arista EOS x1), `inventory/group_vars/`
- `main.py` CLI — `inventory` and `discover` commands
- `tests/test_inventory.py`, `tests/test_discovery.py`

Tested: `pytest tests/test_inventory.py tests/test_discovery.py -q`
— see "Test results" below.

## Phase 2 — Backup, health, reporting

Objective: timestamped backups, health checks with thresholds, and
JSON/CSV reports.

Built:
- `netauto/backup.py` — timestamped backups, per-device failure handling
- `netauto/health.py` — interfaces, CPU/memory, BGP/OSPF validation
- `netauto/reporting.py` — health/backup/inventory reports
- `backups/sample-core-01_2026-12-02.cfg`, `reports/sample_*`
- `tests/test_backup.py`, `tests/test_health.py`, `tests/test_reporting.py`

Tested: `pytest tests/test_backup.py tests/test_health.py tests/test_reporting.py -q`
— see "Test results" below.

## Phase 3 — VLAN automation + Ansible

Objective: templated VLAN provisioning with pre/post-checks, driven
by Ansible playbooks.

Built:
- `netauto/vlan.py` — VlanSpec validation, Jinja2 rendering (IOS + EOS),
  pre-checks, post-checks, dry-run plan
- `templates/` + `ansible/templates/` — ios_vlan, ios_interface,
  eos_vlan, bgp_ospf, report templates
- `ansible/` — ansible.cfg, site.yml, 4 playbooks, 3 roles
  (backup / health / vlan with handlers), `--check` dry-run support
- `tests/test_vlan.py`

Tested: `pytest tests/test_vlan.py -q`; playbooks parsed as YAML.
Ansible syntax-check was attempted — see "Test results".

## Phase 4 — Lab, docs, CI, hardening

Objective: a deployable simulated lab, full documentation, CI, and a
security/cleanup pass.

Built:
- `lab/containerlab/topology.yml` + README (FRR spine/leaf, limitations)
- `lab/docker-compose.yml` — mock-device containers
- `docs/ARCHITECTURE.md`, `docs/LAB.md`, `docs/TROUBLESHOOTING.md`
- `.github/workflows/ci.yml` — Python 3.12/3.13, pytest, py_compile,
  mock CLI smoke test, yamllint, Ansible syntax-check
- `.env.example`, `requirements.txt`, `requirements-dev.txt`
- Security pass: grep for hardcoded passwords/API keys (none found
  except env-var names); real backups gitignored

Tested: full `pytest -q`, `python -m py_compile`, `python3 main.py all`,
YAML parsing of every .yml/.yaml file, Jinja2 template rendering in
tests. See "Test results" below.

## Test results

## Versions actually tested (2026-12-06)

Local run on Python 3.12.3 (system Python; CI also runs 3.13).
Packages installed from the updated requirements and verified with
`pip list` / `ansible-playbook --version`:

| Package | Version tested |
|---|---|
| Python | 3.12.3 (CI matrix: 3.12, 3.13) |
| Netmiko | 4.8.0 |
| NAPALM | 5.2.0 |
| Paramiko | 5.1.0 |
| Jinja2 | 3.1.6 |
| PyYAML | 6.0.4 |
| pytest | 9.2.0 |
| ansible-core | 2.21.7 |
| yamllint | 1.38.0 |
| ansible-lint | 26.11.1 (latest on PyPI; installed in CI, not locally) |

`requirements.txt` / `requirements-dev.txt` use `>=` minimums set to
these latest stable releases, unpinned above the floor.

## Test results (actual output, 2026-12-06)

- `pytest -q`: **30 passed in 0.14s** (pytest 9.2.0, Python 3.12.3).
  One failure was found and fixed during the run: a test asserted the
  port in the VLAN-block render instead of the interface render
  (`test_render_ios_vlan`); the test was corrected, not the code.
- `python -m py_compile netauto/*.py main.py tests/*.py`: **OK**
  (also covers the legacy root scripts).
- `python3 main.py all`: **OK** — inventory lists 4 devices; discovery
  finds 3 interfaces per device; backups 4/4 succeeded; health summary
  `{'devices_total': 4, 'devices_ok': 2, 'devices_warning': 1,
  'devices_critical': 1, 'interfaces_down_total': 2}`; report written
  `reports/health_report.json / .csv — 2/4 ok`. The VLAN CLI plan for
  leaf-sw-01 / VLAN 40 GUEST returns `can_apply=True`.
- YAML parse (inventory, Ansible, Containerlab, CI): **16 YAML files
  parsed OK** with `yaml.safe_load`.
- `yamllint -d relaxed inventory/ ansible/ lab/`: **exit 0, no findings**.
- Ansible syntax-check (ansible-core 2.21.7): **all 5 playbooks pass**
  (`discovery.yml`, `backup.yml`, `health_check.yml`,
  `vlan_provision.yml`, `site.yml`). This run caught a real bug the
  earlier YAML-only check had missed: an unterminated quote in
  `ansible/roles/vlan/tasks/main.yml` (`when:` line) — fixed, then
  re-verified with a full YAML parse of all 16 files.
- Jinja2 rendering: exercised in `test_vlan.py` (IOS + EOS templates)
  and by a manual render check — both platforms render correctly.
- Security grep (hardcoded passwords / API keys / `AKIA` keys): **none
  found** — only env-var names (`NETAUTO_PASSWORD`, `ansible_password`)
  appear, as designed.
- Legacy starter scripts still run: `config_backup.py` backs up
  3 devices, `vlan_audit.py` reports 2 FAIL / 1 WARN on sample data,
  `interface_report.py` reports 4 up / 1 down.
