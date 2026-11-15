
# Task

## ID

006_main

## Goal

Wire the whole application at module scope: build the three repositories, the checkout service, and the orders router inside a startup lifecycle; open one in-memory connection on startup and close it on shutdown.

# Participants

## lifespan

### FQN

main::lifespan

### Role

target

### Interface

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Description:
    Manage the application startup and shutdown lifecycle.

    Steps:
    - Open one SQLite connection to :memory: with check_same_thread=False.
    - Enter a finalization scope that guarantees connection closure.
    - Apply the database schema to the shared connection.
    - Create ProductRepository using the shared connection.
    - Create OrderRepository using the shared connection.
    - Create OrderLineRepository using the shared connection.
    - Create CheckoutService using the three repositories.
    - Create the orders router using make_orders_router and the checkout service.
    - Attach exactly one orders router to the application.
    - Yield control to allow the application to serve requests.
    - Close the shared connection when the lifespan exits, including when startup fails after the connection was opened.
    - Allow storage errors from connecting or applying the schema to propagate unchanged.
    - Allow framework errors during startup to propagate unchanged.
    - Do not catch or transform storage or framework exceptions.

    Returns:
    An asynchronous context manager yielding None while the application is running. The shared SQLite connection is closed when the context exits.
    """
    ...
```

## app

### FQN

main::app

### Role

target

### Interface

```python
"""Description:
Module-level FastAPI application.

Steps:
- Create one FastAPI application at module scope.
- Set title to "Shop".
- Set version to "0.1.0".
- Set lifespan to the lifespan function.

Returns:
A module-level FastAPI application configured with the application lifespan.
"""

app: FastAPI = FastAPI(
    title="Shop",
    version="0.1.0",
    lifespan=lifespan,
)
```

# Sequence

```mermaid id="v7p4nq"
sequenceDiagram
    autonumber
    actor Client
    participant App as FastAPI App
    participant L as Lifespan
    participant DB as SQLite
    participant R as Repositories
    participant S as CheckoutService
    participant Router as Orders Router

    Client->>App: Enter application lifespan
    App->>L: Startup
    L->>DB: Connect to :memory: (check_same_thread=False)
    DB-->>L: Connection
    L->>DB: Apply schema
    DB-->>L: Schema applied
    L->>R: Build ProductRepository, OrderRepository, OrderLineRepository
    R-->>L: Repositories
    L->>S: Build CheckoutService(repositories)
    S-->>L: CheckoutService
    L->>Router: make_orders_router(service)
    Router-->>L: Orders router
    L->>App: Include exactly one router
    L-->>App: Yield
    App-->>Client: Application serves requests

    Client->>App: Exit application lifespan
    App->>L: Shutdown
    L->>DB: Close connection
    DB-->>L: Connection closed
    L-->>App: Shutdown complete
```

# Gherkins

## Scenario: app starts and applies schema

### FQNs

- main::lifespan
- main::app
- main_test::test_lifespan_app_starts_and_applies_schema

### Gherkin

```gherkin id="f4g8wx"
Given the application module and its lifespan
When the lifespan is entered via a test client context manager
Then the storage catalog contains the tables products, orders, order_lines
And reading an unknown order returns 404
```
