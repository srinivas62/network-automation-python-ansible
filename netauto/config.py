"""Credential and runtime configuration.

Security rule for this whole project: NEVER hardcode passwords, API keys,
or tokens. Credentials come only from environment variables (or Ansible
Vault on the Ansible side). Mock mode needs no credentials at all.

Environment variables:
    NETAUTO_USERNAME   - device username (real-device mode only)
    NETAUTO_PASSWORD   - device password (real-device mode only)
    NETAUTO_ENABLE     - enable secret, if the platform needs one
    NETAUTO_MOCK       - "1" (default) = simulated devices, "0" = real devices
    NETAUTO_INVENTORY  - path to inventory/devices.yml
    NETAUTO_LOG_LEVEL  - DEBUG | INFO | WARNING | ERROR (default INFO)
"""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    username: str | None
    password: str | None
    enable_secret: str | None
    mock: bool
    inventory_path: str
    log_level: str


def load_settings() -> Settings:
    """Read settings from the environment. No secret is ever logged."""
    return Settings(
        username=os.environ.get("NETAUTO_USERNAME") or None,
        password=os.environ.get("NETAUTO_PASSWORD") or None,
        enable_secret=os.environ.get("NETAUTO_ENABLE") or None,
        mock=os.environ.get("NETAUTO_MOCK", "1") != "0",
        inventory_path=os.environ.get(
            "NETAUTO_INVENTORY", "inventory/devices.yml"),
        log_level=os.environ.get("NETAUTO_LOG_LEVEL", "INFO").upper(),
    )


def require_credentials(settings: Settings) -> tuple[str, str]:
    """Return (username, password) for real-device mode.

    Raises RuntimeError if either is missing — the caller must tell the
    user to set NETAUTO_USERNAME / NETAUTO_PASSWORD, never invent one.
    """
    if settings.mock:
        raise RuntimeError("Credentials are not used in mock mode.")
    if not settings.username or not settings.password:
        raise RuntimeError(
            "Real-device mode needs NETAUTO_USERNAME and NETAUTO_PASSWORD "
            "set in the environment (or Ansible Vault). No default password "
            "is provided by this project.")
    return settings.username, settings.password
