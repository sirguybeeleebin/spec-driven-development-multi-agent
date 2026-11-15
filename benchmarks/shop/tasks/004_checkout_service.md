
# Task

## ID

004_checkout_service

## Goal

Turn a list of order lines into a persisted order; plain-dict API. The service depends on narrow contracts for its three repositories, not on the concrete classes. The caller supplies the order timestamp as a `timestamp: str` argument — the service persists it verbatim and never calls `datetime.now`.

# Participants

## CheckoutError

### FQN

services.checkout::CheckoutError

### Role

target

### Interface

```python
class CheckoutError(Exception):
    """Description:
    Base exception for errors raised by the checkout service.
    """

    pass
```

## CheckoutValidationError

### FQN

services.checkout::CheckoutValidationError

### Role

target

### Interface

```python
class CheckoutValidationError(CheckoutError):
    """Description:
    Exception raised when checkout request validation fails.
    """

    pass
```

## CheckoutStorageError

### FQN

services.checkout::CheckoutStorageError

### Role

target

### Interface

```python
class CheckoutStorageError(CheckoutError):
    """Description:
    Exception raised when a repository rejects a checkout write.
    """

    pass
```

## CheckoutService

### FQN

services.checkout::CheckoutService

### Role

target

### Interface

```python
class CheckoutService:
    """Description:
    Service for validating checkout requests and persisting orders.
    """

    def __init__(
        self,
        products: ProductRepository,
        orders: OrderRepository,
        lines: OrderLineRepository,
    ) -> None:
        """Description:
        Initialize the checkout service with its repository dependencies.

        Steps:
        - Receive the product repository used to retrieve products.
        - Receive the order repository used to persist order headers.
        - Receive the order-line repository used to persist order lines.
        - Associate the repositories with the service.

        Returns:
        None.
        """
        ...

    def checkout(
        self,
        lines: list[dict],
        customer_id: str,
        order_id: str,
        timestamp: str,
    ) -> dict:
        """Description:
        Validate the requested order and persist it with all its order lines.

        Steps:
        - Reject an empty lines list with CheckoutValidationError before calling any repository.
        - Reject lines containing the same product_id more than once with CheckoutValidationError before querying products.
        - For each line, retrieve the product by its product_id through ProductRepository.get.
        - Raise CheckoutValidationError if a requested product does not exist.
        - Compare the line quantity with the retrieved product's stock.
        - Raise CheckoutValidationError if the requested quantity exceeds the product's stock.
        - Complete validation of every line before starting any storage write.
        - Insert the order header through OrderRepository.insert with the supplied order_id and customer_id, status "PENDING", and created_at equal to timestamp.
        - If the order header insert fails, raise CheckoutStorageError and preserve the original exception as its __cause__.
        - For each line in the original input order, insert an order line through OrderLineRepository.insert using the supplied order_id, product_id, qty, unit_amount, and unit_currency.
        - If an order line insert fails, raise CheckoutStorageError and preserve the original exception as its __cause__.
        - Assemble the result from the supplied order values and the values persisted through the repositories, without reading the order back from storage.
        - Return the checkout result.

        Returns:
        A dict with exactly five keys: order_id, customer_id, status, created_at, and lines.
        status is "PENDING".
        created_at is the caller-supplied timestamp, unchanged.
        lines is the input lines list.
        """
        ...
```

## ProductRepository

### FQN

services.checkout::ProductRepository

### Role

related

### Interface

```python
class ProductRepository(Protocol):
    """Description:
    Read-only repository contract for retrieving products during checkout.
    """

    def get(self, product_id: str) -> dict | None:
        """Description:
        Retrieve a product by its identifier.

        Steps:
        - Receive the product identifier.
        - Return the matching product mapping when the product exists.
        - Return None when the product does not exist.

        Returns:
        A product mapping or None.
        """
        ...
```

## OrderRepository

### FQN

services.checkout::OrderRepository

### Role

related

### Interface

```python
class OrderRepository(Protocol):
    """Description:
    Write-only repository contract for persisting order headers.
    """

    def insert(
        self,
        order_id: str,
        customer_id: str,
        status: str,
        created_at: str,
    ) -> None:
        """Description:
        Persist one order header.

        Steps:
        - Receive the order identifier, customer identifier, status, and creation timestamp.
        - Persist the order header with the supplied values.
        - Propagate any storage rejection unchanged.

        Returns:
        None when the order header is persisted successfully.
        """
        ...
```

## OrderLineRepository

### FQN

services.checkout::OrderLineRepository

### Role

related

### Interface

```python
class OrderLineRepository(Protocol):
    """Description:
    Write-only repository contract for persisting order lines.
    """

    def insert(
        self,
        order_id: str,
        product_id: str,
        qty: int,
        unit_amount: str,
        unit_currency: str,
    ) -> None:
        """Description:
        Persist one order line belonging to an order.

        Steps:
        - Receive the order identifier, product identifier, quantity, unit amount, and unit currency.
        - Persist the order line with the supplied values.
        - Propagate any storage rejection unchanged.

        Returns:
        None when the order line is persisted successfully.
        """
        ...
```

# Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Caller
    participant Init as CheckoutService.__init__
    participant S as CheckoutService.checkout
    participant P as ProductRepository
    participant O as OrderRepository
    participant L as OrderLineRepository

    Caller->>Init: __init__(products, orders, lines)
    Init-->>Caller: None

    Caller->>S: checkout(lines, customer_id, order_id, timestamp)

    alt empty lines
        Note over S: Reject request before any repository call
        S-->>Caller: CheckoutValidationError
    end

    alt duplicate product_id
        Note over S: Reject request before querying products
        S-->>Caller: CheckoutValidationError
    end

    loop for each line
        S->>P: get(line["product_id"])
        P-->>S: dict | None
        Note over S: None → CheckoutValidationError
    end

    Note over S: Compare each line quantity with product stock
    Note over S: Any qty > stock → CheckoutValidationError
    Note over S: All lines are validated before storage writes

    alt header write rejected
        S->>O: insert(order_id, customer_id, "PENDING", timestamp)
        O-->>S: raise driver exception
        S-->>Caller: raise CheckoutStorageError from exc
    else header write accepted
        S->>O: insert(order_id, customer_id, "PENDING", timestamp)
        O-->>S: None

        loop for each line in input order
            alt line write rejected
                S->>L: insert(order_id, product_id, qty, unit_amount, unit_currency)
                L-->>S: raise driver exception
                S-->>Caller: raise CheckoutStorageError from exc
            else line write accepted
                S->>L: insert(order_id, product_id, qty, unit_amount, unit_currency)
                L-->>S: None
            end
        end

        Note over S: Assemble result from supplied values
        Note over S: order_id, customer_id, status="PENDING", created_at=timestamp, lines
        S-->>Caller: dict with exactly five keys
    end
```

# Gherkins

## Scenario: checkout persists order and lines

### FQNs

- services.checkout::CheckoutService.__init__
- services.checkout::CheckoutService.checkout

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a product with id "p1" and stock 10 is persisted
And a checkout service over the repositories
And one line for product "p1" with qty 1, unit_amount "10.00", unit_currency "USD"
When checkout is called for customer "c1", order "o1" and timestamp "2026-01-01T00:00:00+00:00"
Then the returned mapping has exactly five keys
And its status is "PENDING"
And its created_at is "2026-01-01T00:00:00+00:00"
And its lines have one element for product "p1"
And the order header "o1" is persisted with created_at "2026-01-01T00:00:00+00:00"
And the line for product "p1" is persisted under order "o1" with qty 1, unit_amount "10.00", unit_currency "USD"
```

## Scenario: empty lines raises CheckoutValidationError

### FQNs

- services.checkout::CheckoutService.checkout
- services.checkout::CheckoutValidationError

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a checkout service over the repositories
When checkout is called with an empty lines list and timestamp "2026-01-01T00:00:00+00:00"
Then it raises CheckoutValidationError
And the order store is untouched
```

## Scenario: missing product raises CheckoutValidationError

### FQNs

- services.checkout::CheckoutService.checkout
- services.checkout::CheckoutValidationError

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And no product with id "p1" is persisted
And a checkout service over the repositories
When checkout is called with one line for product "p1" and timestamp "2026-01-01T00:00:00+00:00"
Then it raises CheckoutValidationError
And the order store is untouched
```

## Scenario: insufficient stock raises CheckoutValidationError

### FQNs

- services.checkout::CheckoutService.checkout
- services.checkout::CheckoutValidationError

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a product with id "p1" and stock 2 is persisted
And a checkout service over the repositories
When checkout is called with one line for product "p1" and qty 5 and timestamp "2026-01-01T00:00:00+00:00"
Then it raises CheckoutValidationError
And the order store is untouched
```

## Scenario: duplicate product raises CheckoutValidationError

### FQNs

- services.checkout::CheckoutService.checkout
- services.checkout::CheckoutValidationError

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a product with id "p1" and stock 10 is persisted
And a checkout service over the repositories
When checkout is called with two lines both for product "p1" and timestamp "2026-01-01T00:00:00+00:00"
Then it raises CheckoutValidationError
And the order store is untouched
And the product repository was never queried
```

## Scenario: header storage rejection raises CheckoutStorageError

### FQNs

- services.checkout::CheckoutService.checkout
- services.checkout::CheckoutStorageError

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a product with id "p1" and stock 10 is persisted
And an order repository that raises a storage exception on insert
And a checkout service over the repositories
And one line for product "p1" with qty 1, unit_amount "10.00", unit_currency "USD"
When checkout is called for customer "c1", order "o1" and timestamp "2026-01-01T00:00:00+00:00"
Then it raises CheckoutStorageError
And the raised exception's __cause__ is the original storage exception
```

## Scenario: line storage rejection raises CheckoutStorageError

### FQNs

- services.checkout::CheckoutService.checkout
- services.checkout::CheckoutStorageError

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a product with id "p1" and stock 10 is persisted
And an order line repository that raises a storage exception on insert
And a checkout service over the repositories
And one line for product "p1" with qty 1, unit_amount "10.00", unit_currency "USD"
When checkout is called for customer "c1", order "o1" and timestamp "2026-01-01T00:00:00+00:00"
Then it raises CheckoutStorageError
And the raised exception's __cause__ is the original storage exception
```

## Scenario: storage error is a subclass of CheckoutError, not validation

### FQNs

- services.checkout::CheckoutService.checkout
- services.checkout::CheckoutStorageError
- services.checkout::CheckoutError
- services.checkout::CheckoutValidationError

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a product with id "p1" and stock 10 is persisted
And an order repository that raises a storage exception on insert
And a checkout service over the repositories
And one line for product "p1" with qty 1, unit_amount "10.00", unit_currency "USD"
When checkout is called for customer "c1", order "o1" and timestamp "2026-01-01T00:00:00+00:00"
Then the raised exception is a CheckoutStorageError
And the raised exception is a CheckoutError
And the raised exception is not a CheckoutValidationError
```
