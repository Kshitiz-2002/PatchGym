"""Tables for the bookkeeper."""

from billing.invoice import Invoice
from billing.money import show


def revenue_by_group(invoice: Invoice) -> dict[str, int]:
    """What was earned with each product group, after the discount."""
    result: dict[str, int] = {}
    for line, discount in zip(invoice.lines, invoice.line_discounts()):
        result[line.group] = result.get(line.group, 0) + line.cents - discount
    return result


def revenue_table(invoice: Invoice) -> str:
    rows = [f"{group}: {show(cents)}" for group, cents in revenue_by_group(invoice).items()]
    return "\n".join([*rows, f"total: {show(invoice.total())}"])
