"""Shared pytest fixtures — mock inventory and mock facts only."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from netauto.inventory import load_inventory  # noqa: E402


@pytest.fixture(scope="session")
def inventory_path():
    return Path(__file__).resolve().parent.parent / "inventory" / "devices.yml"


@pytest.fixture(scope="session")
def devices(inventory_path):
    return load_inventory(inventory_path)


@pytest.fixture()
def leaf_device(devices):
    return next(d for d in devices if d.hostname == "leaf-sw-01")


@pytest.fixture()
def spine_device(devices):
    return next(d for d in devices if d.hostname == "core-rtr-01")
