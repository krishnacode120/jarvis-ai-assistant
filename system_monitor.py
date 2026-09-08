"""
JARVIS - System Monitor Module
Provides real-time CPU, RAM, battery, and disk metrics via psutil.
"""

import os
import time
import psutil
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SystemStats:
    cpu_percent: float
    ram_percent: float
    ram_used_gb: float
    ram_total_gb: float
    battery_percent: float | None
    battery_plugged: bool
    disk_percent: float
    disk_used_gb: float
    disk_total_gb: float


class SystemMonitor:
    """Collects and returns system performance statistics."""

    def __init__(self):
        self._disk = (0.0, 0.0, 1.0)
        self._battery = (None, False)
        self._disk_due = self._battery_due = 0.0
        self._disk_root = os.environ.get("SystemDrive", "C:") + "\\" if os.name == "nt" else "/"

    def get_stats(self) -> SystemStats:
        """Return a snapshot of current system metrics."""
        try:
            cpu = psutil.cpu_percent(interval=None)
        except Exception:
            cpu = 0.0

        try:
            mem = psutil.virtual_memory()
            ram_pct = mem.percent
            ram_used = mem.used / (1024 ** 3)
            ram_total = mem.total / (1024 ** 3)
        except Exception:
            ram_pct, ram_used, ram_total = 0.0, 0.0, 1.0

        now = time.monotonic()
        if now >= self._battery_due:
            self._battery_due = now + 10
            try:
                battery = psutil.sensors_battery()
                self._battery = (battery.percent, battery.power_plugged) if battery else (None, False)
            except Exception:
                logger.debug("Battery sample unavailable", exc_info=True)
        if now >= self._disk_due:
            self._disk_due = now + 30
            try:
                disk = psutil.disk_usage(self._disk_root)
                self._disk = (disk.percent, disk.used / (1024 ** 3), disk.total / (1024 ** 3))
            except Exception:
                logger.debug("Disk sample unavailable", exc_info=True)
        bat_pct, bat_plug = self._battery
        disk_pct, disk_used, disk_total = self._disk

        return SystemStats(
            cpu_percent=cpu,
            ram_percent=ram_pct,
            ram_used_gb=round(ram_used, 1),
            ram_total_gb=round(ram_total, 1),
            battery_percent=bat_pct,
            battery_plugged=bat_plug,
            disk_percent=disk_pct,
            disk_used_gb=round(disk_used, 1),
            disk_total_gb=round(disk_total, 1),
        )

    def get_summary_text(self) -> str:
        """Return a human-readable one-liner of key stats."""
        s = self.get_stats()
        bat = f"{s.battery_percent:.0f}%" if s.battery_percent is not None else "N/A"
        return (
            f"CPU {s.cpu_percent:.0f}%  |  "
            f"RAM {s.ram_percent:.0f}% ({s.ram_used_gb}/{s.ram_total_gb} GB)  |  "
            f"Battery {bat}"
        )
