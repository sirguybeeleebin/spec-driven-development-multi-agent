
# Task

## ID

001_products_repository

## Goal

Read a product row by primary key, returning a mapping with exactly five keys or None.

# Participants

## ProductRepository

### FQN

repositories.products::ProductRepository

### Role

target

### Interface

```python
class ProductRepository:
    """Description:
    Read-only repository for retrieving product records from the product store.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        """Description:
        Initialize the product repository with a SQLite connection.

        Steps:
        - Receive the SQLite connection supplied by the caller.
        - Associate the connection with the repository.

        Returns:
        None.
        """
        ...

    def get(self, product_id: str) -> dict | None:
        """Description:
        Retrieve a product record by its primary key.

        Steps:
        - Receive the product_id to look up.
        - Query the product store for the row whose primary key matches product_id.
        - If no matching row exists, return None.
        - If a matching row exists, construct a plain dictionary containing exactly the product_id, name, price_amount, price_currency, and stock fields.
        - Return the dictionary containing the retrieved product values.

        Returns:
        A dict with exactly five keys — product_id, name, price_amount, price_currency, and stock — when the product exists, or None when no matching product exists.
        """
        ...
```

# Gherkins

## Scenario: get returns product

### FQNs

- repositories.products::ProductRepository.__init__
- repositories.products::ProductRepository.get
- repositories.products::test_get_returns_product

### Gherkin

```gherkin id="1ab0zq"
Given an empty product store with the schema applied
And a product with id "p1", name "Pen", price "2.00" USD, stock 5 is inserted directly
And a ProductRepository wrapping the storage connection
When the product with id "p1" is looked up
Then the result has exactly five keys
And its product_id is "p1"
And its name is "Pen"
And its price_amount is "2.00"
And its price_currency is "USD"
And its stock is 5
```

## Scenario: get missing returns none

### FQNs

- repositories.products::ProductRepository.__init__
- repositories.products::ProductRepository.get
- repositories.products::test_get_missing_returns_none

### Gherkin

```gherkin id="o2o9jq"
Given an empty product store with the schema applied
And a ProductRepository wrapping the storage connection
When the product with an unknown id is looked up
Then the result is none
```
