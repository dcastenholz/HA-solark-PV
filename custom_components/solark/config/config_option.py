"""Shared functionality for Sol-Ark configuration entities."""

from __future__ import annotations

import logging
from typing import Any

_LOGGER = logging.getLogger(__name__)


class SolArkOptionEntityMixin:
    """Mixin for logging Sol-Ark configuration option changes."""

    _entry: Any
    option_key: str

    def _log_option_change(self, old_value: Any, new_value: Any) -> None:
        """Log a configuration option change."""
        if old_value == new_value:
            return

        _LOGGER.debug(
            "Option changed: %s (%s): %s -> %s",
            self.option_key,
            self._entry.title,
            old_value,
            new_value,
        )
