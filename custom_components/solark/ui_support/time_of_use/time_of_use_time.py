"""Classes for representing and validating Time of Use times in HHMM integer format."""

from dataclasses import dataclass
from datetime import time
from typing import Self


@dataclass(frozen=True, slots=True)
class TimeOfUse_Time:
    """Represent a validated Time of Use time in HHMM integer format."""

    value: int

    def __post_init__(self) -> None:
        """Validate that the value represents a valid 24-hour HHMM time."""
        if isinstance(self.value, bool) or not isinstance(self.value, int):
            raise TypeError("Time must be an integer.")

        hours, minutes = divmod(self.value, 100)

        if not 0 <= hours <= 23 or not 0 <= minutes <= 59:
            raise ValueError("Time must be between 0000 and 2359 in HHMM format.")

    # TODO - Get rid of unused properties and methods
    @property
    def hours(self) -> int:
        """Return the hour component of the HHMM value."""
        return self.value // 100

    @property
    def minutes(self) -> int:
        """Return the minute component of the HHMM value."""
        return self.value % 100

    def to_time(self) -> time:
        """Convert the HHMM value to a datetime.time instance."""
        return time(self.hours, self.minutes)

    @classmethod
    def from_time(cls, value: time) -> Self:
        """Create a TimeOfUse_Time instance from a datetime.time instance."""
        return cls(value.hour * 100 + value.minute)

    def __int__(self) -> int:
        """Return the HHMM integer representation."""
        return self.value

    def __str__(self) -> str:
        """Return the time formatted as HH:MM."""
        return f"{self.hours:02d}:{self.minutes:02d}"

    def serialize(self) -> int:
        """Serialize the time to its HHMM integer representation."""
        return self.value

    @classmethod
    def deserialize(cls, value: int) -> Self:
        """Deserialize an HHMM integer into a TimeOfUse_Time instance."""
        return cls(value)
