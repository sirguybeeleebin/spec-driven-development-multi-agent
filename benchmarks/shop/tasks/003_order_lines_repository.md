
# Task

## ID

003_order_lines_repository

## Goal

Persist one order line row, letting any storage rejection propagate unchanged.

# Participants

## OrderLineRepository

### FQN

repositories.order_lines::OrderLineRepository

### Role

target

### Interface

```python id="m3q7va"
class OrderLineRepository:
    """Description:
    Write-only repository for persisting order lines in the order_lines table.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        """Description:
        Initialize the order line repository with a SQLite connection.

        Steps:
        - Receive the SQLite connection supplied by the caller.
        - Associate the connection with the repository.

        Returns:
        None.
        """
        ...

    def insert(
        self,
        order_id: str,
        product_id: str,
        qty: int,
        unit_amount: str,
        unit_currency: str,
    ) -> None:
        """Description:
        Persist one order line for the specified order and product.

        Steps:
        - Receive the order_id, product_id, qty, unit_amount, and unit_currency values.
        - Insert one order line into the order_lines table using the supplied values.
        - Associate the line with the specified order and product.
        - If the storage rejects the insert, propagate the original storage exception unchanged.
        - Do not read the order line back from storage.

        Returns:
        None after successfully persisting one order line row. Any storage exception, including an integrity error caused by a duplicate composite key or a foreign key violation, propagates unchanged.
        """
        ...
```

# Gherkins

## Scenario: insert writes one line

### FQNs

- repositories.order_lines::OrderLineRepository.__init__
- repositories.order_lines::OrderLineRepository.insert
- repositories.order_lines::test_insert_writes_one_line

### Gherkin

```gherkin id="n7k2xe"
Given an empty shop store with the schema applied
And an order with id "o1" and a product with id "p1" are persisted directly
And an OrderLineRepository wrapping the storage connection
When a line for order "o1" and product "p1" is inserted with qty 2 and unit "2.00" USD
Then the order_lines table contains one row for (order_id "o1", product_id "p1")
And that row's qty is 2
```

## Scenario: insert duplicate composite key raises

### FQNs

- repositories.order_lines::OrderLineRepository.__init__
- repositories.order_lines::OrderLineRepository.insert
- repositories.order_lines::test_insert_duplicate_composite_key_raises

### Gherkin

```gherkin id="k9r4tf"
Given an empty shop store with the schema applied
And an order with id "o1" and a product with id "p1" are persisted directly
And an OrderLineRepository wrapping the storage connection
And a line for order "o1" and product "p1" is inserted
When another line for the same order and product is inserted
Then the storage's integrity error is raised unchanged
```

## Scenario: insert with unknown reference raises

### FQNs

- repositories.order_lines::OrderLineRepository.__init__
- repositories.order_lines::OrderLineRepository.insert
- repositories.order_lines::test_insert_with_unknown_reference_raises

### Gherkin

```gherkin id="p4w8zc"
Given an empty shop store with the schema applied
And a product with id "p1" is persisted directly
And an OrderLineRepository wrapping the storage connection
When a line is inserted for an order id that does not exist
Then the storage's referential integrity error is raised unchanged
```
