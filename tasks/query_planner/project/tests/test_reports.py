import pytest

from reports import Query, run

TABLES = {
    "customers": [{"id": 1, "name": "Ada"}, {"id": 2, "name": "Bob"}],
    "orders": [
        {"id": 10, "customer_id": 1, "cents": 500},
        {"id": 11, "customer_id": 1, "cents": 900},
    ],
}


def names(rows):
    return [row["customers.name"] for row in rows]


def test_condition_on_one_table():
    rows = run(Query("customers").where("customers.name", "=", "Bob"), TABLES)
    assert rows == [{"customers.id": 2, "customers.name": "Bob"}]


def test_join_with_condition():
    query = Query("customers").join("orders", "id", "customer_id")
    assert names(run(query, TABLES)) == ["Ada", "Ada"]
    rows = run(query.where("orders.cents", ">", 600), TABLES)
    assert [row["orders.id"] for row in rows] == [11]


def test_left_join_keeps_everybody():
    query = Query("customers").left_join("orders", "id", "customer_id")
    rows = run(query, TABLES)
    assert names(rows) == ["Ada", "Ada", "Bob"]
    assert rows[-1]["orders.id"] is None
    assert names(run(query.where("customers.id", "=", 2), TABLES)) == ["Bob"]


def test_mistakes():
    with pytest.raises(KeyError):
        run(Query("customers").where("customers.age", "=", 3), TABLES)
    with pytest.raises(ValueError):
        run(Query("customers").where("customers.id", "~", 3), TABLES)
