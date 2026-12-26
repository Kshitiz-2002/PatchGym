from dataclasses import dataclass
from datetime import date


@dataclass
class Loan:
    title: str
    kind: str
    member: str
    due: date
    renewals: int = 0

    def overdue(self, today: date) -> bool:
        return today > self.due
