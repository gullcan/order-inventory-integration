# ADR-004: Webhook Processing Strategy

## Status

Accepted

## Context

The system requires automated synchronization when products or orders are created or updated in WooCommerce.

Processing external API requests directly within webhook endpoints may increase response times and introduce reliability issues.

Webhook deliveries may be duplicated, delayed, or received out of order.

## Alternatives

### Synchronous Webhook Processing

- Process synchronization directly within the webhook request.
- Simple initial implementation.
- Increased response latency and timeout risk.

### In-Memory Background Processing

- Return a response before synchronization is completed.
- Reduced response latency.
- Pending tasks may be lost during application restarts.

### Persistent Event Inbox

- Store validated webhook events in PostgreSQL.
- Acknowledge events only after successful database persistence.
- Process pending events using a separate worker.
- Supports durable event storage and deduplication.

### External Message Broker

- Use RabbitMQ, Redis-based queues, or Kafka.
- Supports more advanced distributed processing requirements.
- Introduces additional infrastructure and operational complexity.

## Decision

The Persistent Event Inbox pattern was selected for the initial implementation.

Incoming webhook signatures will be validated using HMAC-SHA256.

Validated events will be stored in PostgreSQL before returning an HTTP 202 response.

A separate worker will process pending events and invoke the synchronization service.

Webhook events will act as synchronization triggers rather than authoritative inventory updates.

Only the metadata required for synchronization will be persisted.

## Rationale

- Durable event storage.
- Reduced risk of event loss during application restarts.
- Separation of event reception and processing.
- Database-level duplicate delivery protection.
- Reduced request processing latency.
- Reuse of the existing PostgreSQL infrastructure.
- Lower operational complexity compared to an external message broker.

## Consequences

### Positive

- Improved reliability.
- Clear separation of responsibilities.
- Traceable event processing.
- Support for future retry and monitoring mechanisms.

### Negative

- Additional database storage requirements.
- Worker implementation and maintenance requirements.
- Potential processing delays.
- Need for event retention and cleanup policies.

## Risk Mitigation

- Verify webhook signatures before persistence.
- Enforce request size limits.
- Apply database-level uniqueness constraints.
- Keep synchronization operations idempotent.
- Retrieve authoritative data from WooCommerce.
- Introduce retry policies and periodic reconciliation.
- Add event processing metrics and failure monitoring.

## Validation Criteria

- Valid signed events are accepted and persisted.
- Identical repeated deliveries do not create duplicate event records.
- Invalid signatures are rejected.
- Modified payloads with original signatures are rejected.
- Events remain available after application restarts.
- Database failures do not result in false successful acknowledgments.
- Pending events are processed by the worker.
- Failed processing attempts can be recovered safely.

Worker processing, retry behavior, event retention, and real WooCommerce delivery must be verified before production deployment.