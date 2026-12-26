"""Returns of single items."""

from billing.invoice import Invoice
from billing.money import percent_of


class Refunds:
    def __init__(self, invoice: Invoice) -> None:
        self._invoice = invoice
        self._returned: set[int] = set()

    def give_back(self, index: int) -> int:
        """Return one line and get the cents that the customer paid for it."""
        if index in self._returned:
            raise ValueError("this item was already returned")
        line = self._invoice.lines[index]
        self._returned.add(index)
        return line.cents - percent_of(line.cents, self._invoice.discount_percent)
