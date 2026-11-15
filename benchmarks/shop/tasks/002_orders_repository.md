
# Task

## ID

002_orders_repository

## Goal

Persist one order header row, letting any storage rejection propagate unchanged.

# Participants

## OrderRepository

### FQN

repositories.orders::OrderRepository

### Role

target

### Interface

```python id="t6m2pr"
class OrderRepository:
    """Description:
    Write-only repository for persisting order headers in the orders table.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        """Description:
        Initialize the order repository with a SQLite connection.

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
        customer_id: str,
        status: str,
        created_at: str,
    ) -> None:
        """Description:
        Persist one order header row using the supplied order values.

        Steps:
        - Receive the order_id, customer_id, status, and created_at values.
        - Insert one order header row into the orders table using the supplied values.
        - If the storage rejects the insert, propagate the original storage exception unchanged.
        - Do not read the order back from storage.

        Returns:
        None after successfully persisting one order header row. Any storage exception, including an integrity error caused by a duplicate order_id, propagates unchanged.
        """
        ...
```

# Gherkins

## Scenario: insert writes header row

### FQNs

- repositories.orders::OrderRepository.__init__
- repositories.orders::OrderRepository.insert
- repositories.orders::test_insert_writes_header_row

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And an OrderRepository wrapping the storage connection
When an order with id "o1", customer "c1", status "PENDING", created at "2024-01-01T00:00:00+00:00" is inserted
Then the orders table contains one row with order_id "o1"
And that row's status is "PENDING"
```

## Scenario: insert duplicate raises

### FQNs

- repositories.orders::OrderRepository.__init__
- repositories.orders::OrderRepository.insert
- repositories.orders::test_insert_duplicate_raises

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And an OrderRepository wrapping the storage connection
And an order with id "o1" is inserted
When another order with the same id "o1" is inserted
Then the storage's integrity error is raised unchanged
```
