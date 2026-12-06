# Lab guide

## What the lab is

A simulated spine/leaf network: 2 spine routers (core-rtr-01/02),
2 leaf switches (leaf-sw-01 Cisco IOS, leaf-sw-02 Arista EOS), and
2 endpoints. No physical hardware is required — everything runs in
mock mode by default, and Containerlab/FRR is optional.

## Option A — mock mode (default, no Docker needed)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 main.py all
pytest -q
```

## Option B — Containerlab (optional)

```bash
containerlab deploy -t lab/containerlab/topology.yml
docker exec -it clab-netauto-lab-spine-01 vtysh
# inside vtysh: show ip ospf neighbor / show ip bgp summary
containerlab destroy -t lab/containerlab/topology.yml
```

See `lab/containerlab/README.md` for the topology and its limits
(FRR is a routing daemon, not a switch ASIC — no real VLAN data-plane).

## Option C — mock-device containers (optional)

```bash
docker compose -f lab/docker-compose.yml up -d
docker compose -f lab/docker-compose.yml down
```

## Running against real devices (advanced)

1. Install the collections: `ansible-galaxy collection install cisco.ios arista.eos`
2. `ansible-vault create inventory/group_vars/vault.yml` — put the
   password there, never in a file in plain text.
3. Set `NETAUTO_MOCK=0` and `NETAUTO_USERNAME` / `NETAUTO_PASSWORD`.
4. Dry-run first: `ansible-playbook ansible/playbooks/vlan_provision.yml --check --diff`
