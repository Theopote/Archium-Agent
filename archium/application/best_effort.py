"""Best-effort degradation helpers — re-export shared logging helper.

Prefer ``from archium.logging import log_best_effort`` in new code. This module
keeps existing application imports stable.
"""

from __future__ import annotations

from archium.logging import log_best_effort

__all__ = ["log_best_effort"]
