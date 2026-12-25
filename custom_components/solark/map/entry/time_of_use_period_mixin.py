"""Mixin for Time of Use period register entries."""

from typing import ClassVar


class TimeOfUsePeriodMixin:
    """Provide a validated Time of Use period number."""

    __slots__ = ("_period",)

    _entry_key_suffix: ClassVar[str]
    _entry_name_suffix: ClassVar[str]

    DEFAULTS = {
        "writable": True,
    }

    def __init__(
        self,
        *,
        period: int,
        **kwargs,
    ) -> None:
        """Initialize the Time of Use period."""
        if isinstance(period, bool) or not isinstance(period, int):
            raise TypeError("'period' must be an integer.")

        if not 1 <= period <= 6:
            raise ValueError("Period must be between 1 and 6.")

        kwargs["key"] = f"timeofuse_{period}_{self._entry_key_suffix}"
        kwargs["name"] = f"Time of Use {period} {self._entry_name_suffix}"

        self._period = period
        super().__init__(**kwargs)

    @property
    def period(self) -> int:
        """Return the Time of Use period number."""
        return self._period
