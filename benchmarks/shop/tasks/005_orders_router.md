
# Task

## ID

005_orders_router

## Goal

Build the orders HTTP surface: request and response models, and one create endpoint on POST /orders that delegates to the checkout operation. The endpoint produces the order timestamp via `datetime.now(timezone.utc).isoformat()` and passes it to `checkout`. Map request rejection to 400, storage rejection to 409, success to 201. Every HTTP status code is a named constant from `fastapi.status`.

# Participants

## CheckoutService

### FQN

routers.orders::CheckoutService

### Role

related

### Interface

```python
class CheckoutService(Protocol):
    """Description:
    Structural contract for the checkout service used by the orders router.
    """

    def checkout(
        self,
        lines: list[dict],
        customer_id: str,
        order_id: str,
        timestamp: str,
    ) -> dict:
        """Description:
        Validate and persist an order with its requested lines.

        Steps:
        - Receive the order lines, customer identifier, order identifier, and timestamp.
        - Validate the order lines and product stock.
        - Persist the order header and its order lines.
        - Return the persisted order data as a mapping.
        - Raise CheckoutValidationError when the checkout request is rejected.
        - Raise CheckoutStorageError when a repository rejects a write.

        Returns:
        An order mapping containing the order_id, customer_id, status, created_at, and lines.
        """
        ...
```

## OrderStatus

### FQN

routers.orders::OrderStatus

### Role

target

### Interface

```python
class OrderStatus(StrEnum):
    """Description:
    String enumeration of the allowed order lifecycle statuses.
    """

    PENDING = "PENDING"
    PAID = "PAID"
    SHIPPED = "SHIPPED"
    CANCELLED = "CANCELLED"
```

## OrderLine

### FQN

routers.orders::OrderLine

### Role

target

### Interface

```python
class OrderLine(BaseModel):
    """Description:
    Immutable request and response model for one order line.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    product_id: str = Field(
        ...,
        title="Product ID",
        description="Identifier of the product this line references.",
    )
    qty: int = Field(
        ...,
        gt=0,
        title="Quantity",
        description="Number of units of the product; strictly positive.",
    )
    unit_amount: str = Field(
        ...,
        title="Unit amount",
        description="Price amount per unit, as a decimal string.",
    )
    unit_currency: str = Field(
        ...,
        title="Unit currency",
        description="Currency code of the unit amount, e.g. USD.",
    )
```

## Order

### FQN

routers.orders::Order

### Role

target

### Interface

```python
class Order(BaseModel):
    """Description:
    Immutable response model for a persisted order.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    order_id: str = Field(
        ...,
        title="Order ID",
        description="Identifier of the persisted order.",
    )
    customer_id: str = Field(
        ...,
        title="Customer ID",
        description="Identifier of the customer who placed the order.",
    )
    status: OrderStatus = Field(
        ...,
        title="Status",
        description="Lifecycle status of the order.",
    )
    created_at: str = Field(
        ...,
        title="Created at",
        description="ISO-8601 timestamp of the moment the order was persisted.",
    )
    lines: list[OrderLine] = Field(
        ...,
        title="Lines",
        description="Order lines persisted with this order, in input order.",
    )
```

## OrderCreate

### FQN

routers.orders::OrderCreate

### Role

target

### Interface

```python
class OrderCreate(BaseModel):
    """Description:
    Request body model for creating an order.
    """

    model_config = ConfigDict(extra="forbid")

    customer_id: str = Field(
        ...,
        title="Customer ID",
        description="Identifier of the customer placing the order.",
    )
    order_id: str = Field(
        ...,
        title="Order ID",
        description="Identifier the caller assigns to the new order.",
    )
    lines: list[OrderLine] = Field(
        ...,
        title="Lines",
        description="Order lines to persist with this order, in the order given.",
    )
```

## make_orders_router

### FQN

routers.orders::make_orders_router

### Role

target

### Interface

```python
def make_orders_router(
    service: CheckoutService,
) -> APIRouter:
    """Description:
    Create an orders router that exposes an HTTP endpoint for creating orders.

    Steps:
    - Import CheckoutValidationError and CheckoutStorageError from the module that owns the checkout service.
    - Create an APIRouter with prefix /orders and tag orders.
    - Register one POST / endpoint with OrderCreate as its request model and Order as its response model.
    - Configure the success response status as status.HTTP_201_CREATED.
    - Receive and validate the OrderCreate request body.
    - Generate the order creation timestamp using datetime.now(timezone.utc).isoformat().
    - Convert OrderCreate.lines to a list of dictionaries.
    - Call service.checkout with lines, customer_id, order_id, and timestamp equal to the generated timestamp.
    - If checkout raises CheckoutValidationError, raise HTTPException with status.HTTP_400_BAD_REQUEST and detail equal to the exception message.
    - Preserve the original CheckoutValidationError as the cause of the HTTPException.
    - If checkout raises CheckoutStorageError, raise HTTPException with status.HTTP_409_CONFLICT and detail equal to the exception message.
    - Preserve the original CheckoutStorageError as the cause of the HTTPException.
    - Do not catch any other exception so unexpected exceptions propagate to FastAPI's default 500 handler.
    - Use named constants from fastapi.status for every HTTP status code used by the router.
    - Return the configured router.

    Returns:
    An APIRouter with one POST / endpoint registered under the /orders prefix. The endpoint returns an Order response with HTTP 201 on success, maps validation failures to HTTP 400, and maps storage failures to HTTP 409.
    """
    ...
```

# Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant R as Orders Router
    participant S as CheckoutService

    Client->>R: POST /orders (OrderCreate)
    R->>R: Validate OrderCreate

    alt invalid body
        R-->>Client: 422 Unprocessable Entity
    else valid body
        R->>R: created_at = datetime.now(timezone.utc).isoformat()
        R->>S: checkout(lines, customer_id, order_id, timestamp=created_at)

        alt CheckoutValidationError
            S-->>R: Raises CheckoutValidationError
            R-->>Client: 400 Bad Request
        else CheckoutStorageError
            S-->>R: Raises CheckoutStorageError
            R-->>Client: 409 Conflict
        else success
            S-->>R: dict (5 keys)
            R-->>Client: 201 Created
        end
    end
```

# Gherkins

## Scenario: create returns 201

### FQNs

- routers.orders::make_orders_router
- routers.orders::test_create_returns_201

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a product with id "p1" and stock 10 is persisted
And the current UTC time is pinned to "2026-01-01T00:00:00+00:00"
And a test client over the orders router
When a valid create request is sent for customer "c1" and order "o1" with one line for "p1"
Then the response status is 201
And the body's status is "PENDING"
And the body's created_at is "2026-01-01T00:00:00+00:00"
```

## Scenario: create with empty lines returns 400

### FQNs

- routers.orders::make_orders_router
- services.checkout::CheckoutValidationError
- routers.orders::test_create_with_empty_lines_returns_400

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a checkout service whose checkout raises CheckoutValidationError with message "lines must not be empty"
And a test client over the orders router
When a create request is sent with an empty lines list
Then the response status is 400
And the response body's detail is "lines must not be empty"
```

## Scenario: create with missing product returns 400

### FQNs

- routers.orders::make_orders_router
- services.checkout::CheckoutValidationError
- routers.orders::test_create_with_missing_product_returns_400

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a checkout service whose checkout raises CheckoutValidationError with message "product not found"
And a test client over the orders router
When a create request is sent with a line for an unknown product
Then the response status is 400
And the response body's detail is "product not found"
```

## Scenario: create with duplicate order returns 409

### FQNs

- routers.orders::make_orders_router
- services.checkout::CheckoutStorageError
- routers.orders::test_create_with_duplicate_order_returns_409

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a checkout service whose checkout raises CheckoutStorageError with message "order already exists"
And a test client over the orders router
When a create request is sent for customer "c1" and order "o1"
Then the response status is 409
And the response body's detail is "order already exists"
```

## Scenario: create does not dispatch on message text

### FQNs

- routers.orders::make_orders_router
- services.checkout::CheckoutStorageError
- routers.orders::test_create_does_not_dispatch_on_message_text

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a checkout service whose checkout raises CheckoutStorageError with message "lines must not be empty"
And a test client over the orders router
When a create request is sent for customer "c1" and order "o1"
Then the response status is 409
And the response status is not 400
```

## Scenario: create with unexpected exception returns 500

### FQNs

- routers.orders::make_orders_router
- routers.orders::test_create_with_unexpected_exception_returns_500

### Gherkin

```gherkin
Given an empty shop store with the schema applied
And a checkout service whose checkout raises RuntimeError with message "boom"
And a test client over the orders router
When a create request is sent for customer "c1" and order "o1"
Then the response status is 500
```
