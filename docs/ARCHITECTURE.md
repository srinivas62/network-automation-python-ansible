# Architecture

```mermaid
flowchart TB
    Inv[inventory/devices.yml<br/>YAML inventory] --> Py[netauto package<br/>Python 3.12]
    Py --> Disc[discovery.py<br/>Netmiko / NAPALM<br/>+ MockDevice]
    Py --> Back[backup.py<br/>timestamped configs]
    Py --> Health[health.py<br/>interfaces, CPU/mem<br/>BGP / OSPF]
    Py --> Vlan[vlan.py<br/>Jinja2 templates<br/>pre/post-checks]
    Disc & Back & Health --> Rep[reporting.py<br/>JSON / CSV]
    Py --> CLI[main.py CLI<br/>mock mode by default]
    Inv --> Ans[Ansible playbooks<br/>network_cli, Vault]
    Ans --> Disc
    Ans --> Back
    Ans --> Health
    Ans --> Vlan
    Vlan --> Tpl[templates/*.j2<br/>IOS + EOS]
    Rep --> Out[reports/*.json / *.csv]
    Back --> Bk[backups/*.cfg]
```

## Modules and data flow

1. **Inventory** (`netauto/inventory.py`) is the single source of truth.
   YAML in, validated `Device` objects out. Every other module takes
   devices, never raw YAML.
2. **Discovery** (`netauto/discovery.py`) wraps Netmiko/NAPALM behind a
   `MockDevice` for offline use. The real path is a separate function,
   so mock behaviour is never mixed with live credentials.
3. **Backup** (`netauto/backup.py`) writes one timestamped file per
   device. Failures are status data, not exceptions that kill the run.
4. **Health** (`netauto/health.py`) evaluates facts against thresholds
   (CPU 70/90, memory 80/95, interface errors > 100) and routing state
   (BGP must be Established, OSPF must be Full).
5. **VLAN** (`netauto/vlan.py`) renders Jinja2 templates per platform
   and runs pre-checks (VLAN exists? port busy?) and post-checks
   (rendered config contains the VLAN, name and ports?) before anything
   is applied. Ansible applies it, with `--check` for dry-run.
6. **Reporting** (`netauto/reporting.py`) is pure functions of the
   results — JSON/CSV writers, health rows, failed-interface lists.

## Security

- No password, key or token is hardcoded anywhere. `grep -r` for
  `password = "` / API keys returns nothing except the *names* of the
  environment variables in `netauto/config.py` and `.env.example`.
- Real credentials: `NETAUTO_USERNAME` / `NETAUTO_PASSWORD` env vars
  for Python, Ansible Vault (`ansible-vault create`) for playbooks.
- Backups are gitignored; only a labelled sample backup is committed.
- The Containerlab lab uses RFC 1918 / documentation addresses only.

## Extensibility to Arista EOS (and beyond)

- Add the vendor to `inventory.py` (`SUPPORTED_VENDORS` +
  `NETMIKO_DEVICE_TYPES`), add an EOS Jinja2 template, add a
  `group_vars/eos.yml`. The Python modules already branch on
  `platform` — no module rewrite is needed.
- Adding a platform = inventory entry + template + group vars.
  That is the whole change surface by design.
