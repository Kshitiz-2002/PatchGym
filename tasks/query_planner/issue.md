# "Customers without an order" lists everybody

I want a list of customers who never ordered anything:

    Query("customers").left_join("orders", "id", "customer_id")
        .where("orders.id", "is", None)

I get all my customers, also those with many orders, and the order columns are empty for all of
them.

The list "customers with an open order" is wrong as well. With `.where("orders.status", "=",
"open")` I also get customers who have no open order at all, with empty order columns.

Conditions on columns of the customers work, and with a normal `join` all my reports are right.
