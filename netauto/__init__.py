"""netauto — enterprise network automation package (simulated/mock-first).

Modules: inventory, discovery, backup, health, vlan, reporting, utils, config.
Every module runs in mock mode by default: no real device, no credentials,
no network traffic. Pass ``mock=False`` only with real devices and
credentials supplied via environment variables (see config.py).
"""
__version__ = "1.0.0"
__all__ = ["inventory", "discovery", "backup", "health", "vlan", "reporting", "utils", "config"]
