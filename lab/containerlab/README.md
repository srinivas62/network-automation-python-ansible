# Containerlab lab

Simulated spine/leaf network using FRRouting (FRR) containers.

## Topology

2 spine routers (spine-01, spine-02) + 2 leaf switches (leaf-01, leaf-02)
+ 2 Linux endpoints (host-01 in VLAN 10, host-02 in VLAN 20).
Spine-leaf links run OSPF in area 0; the spines peer iBGP (AS 65001).

## Deploy

```bash
containerlab deploy -t lab/containerlab/topology.yml
containerlab inspect -t lab/containerlab/topology.yml
# Inside a node: docker exec -it clab-netauto-lab-spine-01 vtysh
#   show ip ospf neighbor
#   show ip bgp summary
containerlab destroy -t lab/containerlab/topology.yml
```

## Limitations of simulated platforms

- FRR is a routing daemon, not a switch ASIC: no real VLAN data-plane,
  no STP, no hardware forwarding counters. VLAN work is validated by
  the Python/Ansible modules in mock mode, not by FRR forwarding.
- vEOS / IOS images are vendor images and are NOT included — substitute
  them only if you hold a licence. The automation code is platform
  agnostic: the same inventory + templates drive IOS and EOS.
- Management IPs above are lab-only (RFC 1918). Nothing here touches
  a production network.
