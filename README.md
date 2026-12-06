# Network Automation Using Python and Ansible

> Enterprise-style network automation framework — device discovery,
> configuration backup, health monitoring, VLAN provisioning and
> reporting — built with Python, Ansible, Netmiko/NAPALM and Jinja2,
> on simulated devices. No physical hardware required.

[![CI](https://github.com/srinivas62/network-automation-python-ansible/actions/workflows/ci.yml/badge.svg)](https://github.com/srinivas62/network-automation-python-ansible/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue)
![Ansible](https://img.shields.io/badge/ansible-core-2.21-red)
![License](https://img.shields.io/badge/license-MIT-green)

## Project overview

This project automates the repetitive, error-prone work of running an
enterprise network: keeping an inventory, discovering what is actually
out there, backing up configs every night, checking device health,
provisioning VLANs the same way every time, and reporting on all of it.

It is a **hands-on lab project** by Srinivasulu Manjula, Senior Cloud
Network Engineer (AWS, Azure; BGP/OSPF, Terraform, Python, Ansible;
CCNA). All devices are **simulated / mock** — no production network,
no real hostnames, no real credentials. The code paths for real devices
(Netmiko/NAPALM, Ansible network modules, Vault) are implemented and
clearly separated from the mock path, so the framework is honest about
what it does offline and ready to point at a lab when you have one.

## Business problem

- Configs are backed up by hand, or not at all — a failed device
  means rebuilding from memory.
- Nobody knows which interfaces are down, which BGP/OSPF neighbours
  are flapping, or which VLAN a port is really in, until users complain.
- VLAN changes are done by pasting commands into a terminal — no
  pre-check, no validation, no audit trail.
- Every engineer does it a slightly different way.

This project answers each of those with one framework: inventory as
code, automated discovery, timestamped backups, health checks with
thresholds, templated VLAN provisioning with pre/post-checks, and
JSON/CSV reports a manager can read.

## Architecture

```mermaid
flowchart TB
    Inv[inventory/devices.yml] --> Py[netauto package]
    Py --> Disc[discovery<br/>Netmiko/NAPALM + MockDevice]
    Py --> Back[backup<br/>timestamped .cfg]
    Py --> Health[health<br/>interfaces, CPU/mem, BGP/OSPF]
    Py --> Vlan[vlan<br/>Jinja2 + pre/post-checks]
    Disc & Back & Health --> Rep[reporting<br/>JSON / CSV]
    Inv --> Ans[Ansible playbooks<br/>backup, health, VLAN]
    Ans --> Vlan
    Vlan --> Tpl[templates/*.j2<br/>IOS + EOS]
```

Full detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
Lab topology: [docs/LAB.md](docs/LAB.md) and
[lab/containerlab/README.md](lab/containerlab/README.md).

## Technologies

| Area | Technology |
|---|---|
| Language | Python 3.12 / 3.13 |
| Automation | Ansible (ansible-core 2.21), ansible-lint |
| Device access | Netmiko, NAPALM, Paramiko |
| Templating | Jinja2 |
| Data | YAML inventory, JSON/CSV reports |
| Lab | Containerlab + FRRouting, Docker (optional) |
| Testing | pytest, GitHub Actions CI |

## Features

- **Inventory (Module 1)** — YAML inventory, validation (required
  fields, unique hostnames/IPs, supported vendors), filtering by
  role/vendor/platform/site.
- **Discovery (Module 2)** — hostname, model, OS, serial, interfaces;
  JSON + CSV export. Mock mode offline; Netmiko path for real devices.
- **Backup (Module 3)** — timestamped `backups/<host>_<ts>.cfg`,
  per-device failure handling, logging. Real backups are gitignored.
- **Health (Module 4)** — reachability, interface status, CPU/memory
  thresholds, BGP (Established) and OSPF (Full) neighbour validation.
- **VLAN (Module 5)** — Jinja2 templates for Cisco IOS and Arista EOS,
  pre-checks (VLAN exists? port busy?), post-checks, dry-run plan,
  Ansible playbooks with `--check`.
- **Reporting (Module 6)** — CSV/JSON health, inventory and backup
  reports; failed-interface lists.

## Installation

```bash
# Requires Python 3.12 or 3.13 (tested on 3.12.3 locally; CI covers 3.12 and 3.13)
git clone https://github.com/srinivas62/network-automation-python-ansible.git
cd network-automation-python-ansible
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt   # pytest, ansible-core, linters
```

Optional, for the Containerlab lab: install
[Containerlab](https://containerlab.dev/) and Docker.

## Configuration

No credentials are stored in this repo. Mock mode (the default) needs
none. For real devices:

```bash
cp .env.example .env        # fill in, never commit .env
export NETAUTO_USERNAME=netadmin
export NETAUTO_PASSWORD='...'   # from your vault
export NETAUTO_MOCK=0
```

Ansible side: `ansible-vault create inventory/group_vars/vault.yml`.
Edit the inventory in `inventory/devices.yml` — 2 spine routers and
2 leaf switches are provided as sample data.

## Execution examples

```bash
# List the inventory
python3 main.py inventory

# Discover all devices (mock) -> reports/discovery.json + .csv
python3 main.py discover

# Back up all configs -> backups/
python3 main.py backup

# Health-check all devices
python3 main.py health

# Full report -> reports/health_report.json + .csv
python3 main.py report

# Dry-run a VLAN (no change is applied by the plan itself)
python3 main.py vlan --host leaf-sw-01 --vlan 40 --name GUEST \
    --port GigabitEthernet1/0/5

# Ansible — dry-run first, then apply
ansible-playbook ansible/playbooks/vlan_provision.yml --check --diff
ansible-playbook ansible/playbooks/backup.yml
ansible-playbook ansible/playbooks/health_check.yml
```

## Sample outputs

Sample outputs below are **actual tested output** from the mock lab
(see [PHASES.md](PHASES.md) for the full test log). Sample report files
live in `reports/` and are labelled as sample data.

```
$ python3 main.py inventory
core-rtr-01    10.0.0.11      cisco   cisco_ios    spine  lab-dc-01
core-rtr-02    10.0.0.12      cisco   cisco_ios    spine  lab-dc-01
leaf-sw-01     10.0.0.13      cisco   cisco_ios    leaf   lab-dc-01
leaf-sw-02     10.0.0.14      arista  arista_eos   leaf   lab-dc-01

$ python3 main.py health
{'devices_total': 4, 'devices_ok': 2, 'devices_warning': 1,
 'devices_critical': 1, 'interfaces_down_total': 2, ...}
  core-rtr-01: ok — healthy
  core-rtr-02: critical — 1 interface(s) down: GigabitEthernet0/2;
    OSPF neighbour(s) not Full: 10.0.0.14
  leaf-sw-01: ok — healthy
  leaf-sw-02: warning — 1 interface(s) down: Ethernet3;
    1 interface(s) over error threshold

$ python3 main.py vlan --host leaf-sw-01 --vlan 40 --name GUEST \
    --port GigabitEthernet1/0/5
VLAN 40 (GUEST) on leaf-sw-01: can_apply=True
vlan 40
 name GUEST
 exit
interface GigabitEthernet1/0/5
 switchport mode access
 switchport access vlan 40
 no shutdown
 exit
```

Health report (sample, `reports/sample_health_report.csv`):

```csv
hostname,status,reachable,interfaces_total,interfaces_up,interfaces_down,cpu_percent,memory_percent,issues
core-rtr-01,ok,True,3,3,,12,38,
core-rtr-02,critical,True,3,2,GigabitEthernet0/2,9,34,1 interface(s) down: GigabitEthernet0/2; OSPF neighbour(s) not Full: 10.0.0.14
leaf-sw-01,ok,True,3,3,,7,29,
leaf-sw-02,warning,True,3,2,Ethernet3,5,22,1 interface(s) down: Ethernet3; 1 interface(s) over error threshold
```

## Screenshots

Screenshots are not committed to this repo (no live lab was run for
screenshots in CI). To take your own: run `python3 main.py report`,
open `reports/health_report.json`, and screenshot the terminal output
and the GitHub Actions CI run for this repo.

## Testing

```bash
pytest -q                 # unit tests, mock data only, no network
python -m py_compile netauto/*.py main.py tests/*.py
python3 main.py all       # end-to-end smoke test in mock mode
```

CI (`.github/workflows/ci.yml`) runs the same on Python 3.12 and 3.13:
install, py_compile, pytest, the mock CLI smoke test, YAML lint and Ansible
syntax-checks when Ansible is installed.

### Versions actually tested (2026-12-06, local run on Python 3.12.3)

| Package | Version tested |
|---|---|
| Python | 3.12.3 (CI also runs 3.13) |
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

## Project structure

```
network-automation-python-ansible/
├── main.py                    # CLI entry point (mock mode by default)
├── netauto/                   # Python package (inventory, discovery, ...)
├── inventory/                 # devices.yml + group_vars (IOS / EOS)
├── ansible/                   # ansible.cfg, site.yml, playbooks, roles, templates
├── templates/                 # Jinja2 templates (IOS + EOS, BGP/OSPF)
├── lab/                       # Containerlab topology + docker-compose mock lab
├── data/                      # sample interfaces / BGP / OSPF / inventory
├── backups/                   # timestamped configs (gitignored, 1 sample kept)
├── reports/                   # sample health / inventory reports
├── tests/                     # pytest suite (mock data, no network)
├── docs/                      # ARCHITECTURE.md, LAB.md, TROUBLESHOOTING.md
└── .github/workflows/ci.yml   # GitHub Actions CI
```

Legacy starter scripts (`config_backup.py`, `vlan_audit.py`,
`interface_report.py`, `devices.csv`) are kept at the repo root for
reference — the `netauto/` package is the current implementation.

## Future enhancements

- NAPALM `get_facts()` / `get_bgp_neighbors()` on the real-device path
- NetBox as the inventory source of truth (replacing static YAML)
- Scheduled backups via GitHub Actions (cron) with artifact upload
- Slack/email alerting when a device goes critical
- Terraform + Containerlab provisioning of the lab itself
- Diff-based config change detection and approval workflow
- Arista CloudVision / Cisco DNA Center API integration

## License

MIT — see [LICENSE](LICENSE).
