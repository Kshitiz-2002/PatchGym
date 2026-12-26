"""A parking ticket and its receipt."""

from dataclasses import dataclass
from datetime import datetime

from garage.fees import parking_fee


@dataclass
class Ticket:
    plate: str
    kind: str
    entered: datetime
    left: datetime | None = None

    def minutes(self) -> int:
        """Whole minutes parked. Seconds are dropped in the customer's favour."""
        if self.left is None:
            raise ValueError("the vehicle has not left yet")
        return int((self.left - self.entered).total_seconds() // 60)

    def receipt(self) -> str:
        minutes = self.minutes()
        fee = parking_fee(self.kind, minutes)
        return (
            f"{self.plate}  {minutes // 60}h{minutes % 60:02d}  "
            f"{fee // 100}.{fee % 100:02d}"
        )
