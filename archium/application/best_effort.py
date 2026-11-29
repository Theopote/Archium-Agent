"""Best-effort degradation helpers — log, don't silently swallow."""

from __future__ import annotations

import logging


def log_best_effort(
    logger: logging.Logger,
    what: str,
    exc: BaseException,
) -> None:
    """Record an optional-path failure without aborting the caller.

    Use instead of bare ``except Exception: pass`` so operators can locate
    silent degradation (LLM parse, optional retrieval, side-effect emit).
    """
    logger.warning("best-effort failed (%s): %s", what, exc, exc_info=True)
