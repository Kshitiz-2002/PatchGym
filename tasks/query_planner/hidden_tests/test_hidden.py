import pytest

from reports import Query, run

TABLES = {
    "customers": [
        {"id": 1, "name": "Ada", "city": "Rome"},
        {"id": 2, "name": "Bob", "city": "Oslo"},
        {"id": 3, "name": "Cem", "city": "Rome"},
    ],
    "orders": [
        {"id": 10, "customer_id": 1, "status": "open", "cents": 500},
        {"id": 11, "customer_id": 1, "status": "paid", "cents": 900},
        {"id": 12, "customer_id": 2, "status": "paid", "cents": 100},
    ],
}
LEFT = Query("customers").left_join("orders", "id", "customer_id")
INNER = Query("customers").join("orders", "id", "customer_id")


def result(query):
    return [(row["customers.name"], row["orders.id"]) for row in run(query, TABLES)]


def test_customers_without_an_order():
    assert result(LEFT.where("orders.id", "is", None)) == [("Cem", None)]


def test_customers_with_an_open_order():
    assert result(LEFT.where("orders.status", "=", "open")) == [("Ada", 10)]


def test_conditions_on_both_tables():
    query = LEFT.where("customers.city", "=", "Rome").where("orders.cents", ">", 600)
    assert result(query) == [("Ada", 11)]
    query = LEFT.where("customers.city", "=", "Oslo").where("orders.id", "is", None)
    assert result(query) == []


def test_left_join_without_conditions():
    assert result(LEFT) == [("Ada", 10), ("Ada", 11), ("Bob", 12), ("Cem", None)]


def test_normal_join_gives_the_same_rows_as_before():
    assert result(INNER.where("orders.status", "=", "paid")) == [("Ada", 11), ("Bob", 12)]
    assert result(INNER.where("orders.id", "is", None)) == []


def test_unknown_columns_are_still_reported():
    with pytest.raises(KeyError):
        run(LEFT.where("orders.colour", "=", "red"), TABLES)
