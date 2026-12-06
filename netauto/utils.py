"""Shared helpers: logging, timestamps, filesystem, safe shell-free ping."""
import logging
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_LOG_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"


def get_logger(name: str, level: str = "INFO") -> logging.Logger:
    """Return a named logger (idempotent — handlers are added once)."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(DEFAULT_LOG_FORMAT))
        logger.addHandler(handler)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.propagate = False
    return logger


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def timestamp(fmt: str = "%Y-%m-%d_%H%M%S") -> str:
    return utc_now().strftime(fmt)


def today() -> str:
    return utc_now().strftime("%Y-%m-%d")


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def ping(host: str, timeout: int = 2) -> bool:
    """ICMP reachability check. Returns False on any error (never raises).

    NOTE: in this repo the health module uses mock reachability by
    default; ping() is only used when a caller explicitly opts into a
    live check against a lab device.
    """
    try:
        result = subprocess.run(
            ["ping", "-c", "1", "-W", str(timeout), host],
            capture_output=True, timeout=timeout + 2)
        return result.returncode == 0
    except Exception:
        return False
