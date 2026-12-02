# ADR-002: Database Selection

## Status

Accepted

## Context

The Order and Inventory Integration System requires a reliable database to store product information, inventory levels, and order records.

The system must maintain data consistency, prevent duplicate order processing, and handle concurrent inventory updates safely.

Order creation and inventory updates must be executed within a single atomic transaction to prevent inconsistent data and overselling.

The database should also support future integrations, increasing transaction volumes, and production deployment.

## Alternatives

### SQLite

- Lightweight and easy to configure.
- Requires no separate database server.
- Supports relational data and ACID transactions.
- Suitable for local development and small-scale applications.
- Limited concurrent write capabilities.

### MongoDB

- Flexible document-based data model.
- Supports multi-document transactions.
- Suitable for applications with evolving or unstructured data.
- Requires a different approach to relational integrity and data modeling.

### PostgreSQL

- Supports relational data modeling and referential integrity.
- Provides ACID-compliant transactions.
- Supports row-level locking and concurrent database operations.
- Provides database-level constraints to maintain data integrity.
- Suitable for production environments and future system expansion.

## Decision

PostgreSQL 17 was selected as the primary database.

SQLAlchemy is used as the ORM layer, and Psycopg is used as the PostgreSQL database driver.

Docker Compose is used to manage the local database environment, with a persistent volume to preserve database records across container restarts and recreation.

## Rationale

PostgreSQL was selected for the following reasons:

- Strong relational integrity between products and orders.
- Atomic transactions for order creation and inventory updates.
- Row-level locking to prevent race conditions during concurrent inventory operations.
- Primary key constraints to prevent duplicate order records.
- Foreign key and check constraints to enforce data integrity.
- Support for concurrent database operations and future application growth.
- Compatibility with the selected Python and FastAPI technology stack.

## Consequences

### Positive

- Improved data consistency and reliability.
- Reduced risk of overselling and duplicate order processing.
- Clear relational structure for future business requirements.
- A database foundation suitable for production deployment.

### Negative

- Additional infrastructure and configuration requirements.
- Increased resource consumption compared to SQLite.
- Database maintenance, monitoring, and backup responsibilities.
- Potential connection failures between the application and the database.
- Row-level locking may introduce contention and increase response times under heavy workloads.

## Risk Mitigation

The initial implementation uses database constraints, transaction management, row-level locking, connection pooling, and persistent storage.

Future improvements will include:

- Database migrations using Alembic.
- Automated database backups and recovery procedures.
- Database performance monitoring.
- Concurrent transaction testing.
- Deadlock detection and retry strategies.
- Production-grade database security and access management.

## Validation Criteria

- Valid orders are stored successfully.
- Inventory is reduced by the correct quantity.
- Duplicate order records are rejected.
- Orders with insufficient inventory are rejected.
- Failed transactions do not leave partial database changes.
- Data remains available after database container recreation.
- Concurrent orders cannot reduce inventory below zero.

Concurrent transaction safety and failure recovery must be verified through automated integration tests before production deployment.