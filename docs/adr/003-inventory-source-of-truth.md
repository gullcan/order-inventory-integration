# ADR-003: Inventory Source of Truth

## Status

Accepted

## Context

The Order and Inventory Integration System integrates with WooCommerce to retrieve product information, inventory levels, and order records through the REST API.

Both WooCommerce and the local PostgreSQL database can store inventory information. However, allowing multiple systems to independently modify the same physical inventory may introduce data inconsistencies, synchronization conflicts, duplicate stock deductions, and overselling.

The system requires a clearly defined inventory authority to establish data ownership, maintain consistency, and reduce synchronization complexity.

The integration must also account for API failures, outdated inventory information, repeated synchronization requests, and changes in order lifecycle status.

## Alternatives

### WooCommerce as the Inventory Authority

- WooCommerce manages inventory operations for its products.
- The local PostgreSQL database maintains a synchronized representation of WooCommerce inventory.
- Inventory information is retrieved through the WooCommerce REST API.
- The integration service does not independently deduct or restore WooCommerce-managed inventory.
- The local system depends on successful synchronization to maintain data freshness.

### Local Database as the Inventory Authority

- PostgreSQL becomes the central authority for inventory management.
- Inventory updates are calculated and managed by the local application.
- Stock changes must be propagated to WooCommerce.
- Provides greater control over centralized inventory operations.
- Requires write permissions, reliable synchronization mechanisms, and additional failure recovery strategies.
- May require changes to existing WooCommerce inventory management workflows.

### Bidirectional Inventory Synchronization

- Both systems can initiate inventory updates.
- Provides flexibility for operations across multiple platforms.
- Requires explicit data ownership and conflict resolution policies.
- Introduces risks such as conflicting updates, lost updates, synchronization loops, and inconsistent inventory states.
- Increases implementation, testing, monitoring, and maintenance complexity.

## Decision

WooCommerce was selected as the Single Source of Truth for WooCommerce-managed inventory.

The initial implementation will use unidirectional synchronization from WooCommerce to the local PostgreSQL database.

The WooCommerce REST API will provide product information, inventory quantities, and order records.

The local PostgreSQL database will maintain a synchronized, read-only representation of WooCommerce-managed inventory from the perspective of local business operations.

Only the integration service may update the local representation using validated data retrieved from WooCommerce.

The integration service will not independently deduct or restore inventory based on imported WooCommerce orders.

Locally managed products will remain separate from WooCommerce-managed products and will continue to follow their existing transactional inventory management rules.

Products from different sources will not be treated as the same physical inventory unless an explicit mapping and shared inventory ownership policy are established.

## Rationale

WooCommerce was selected as the inventory authority for the following reasons:

- Clear data ownership and responsibility.
- Prevention of duplicate inventory deductions.
- Reduced risk of conflicting inventory updates and overselling caused by integration errors.
- Simplified synchronization and failure recovery processes.
- Reduced architectural and operational complexity.
- Compatibility with the existing read-only WooCommerce API credentials.
- Preservation of WooCommerce's native inventory management behavior.
- Support for incremental system development without introducing unnecessary bidirectional synchronization mechanisms.

The selected approach also follows the principles of loose coupling, least privilege, and separation of concerns.

## Data Ownership

WooCommerce is responsible for inventory changes associated with WooCommerce-managed products.

The local integration service is responsible for retrieving, validating, transforming, and persisting external inventory data.

The local database is not authorized to independently modify WooCommerce-managed inventory through local order-processing operations.

External records are identified using the source system and external identifiers.

## Data Consistency

The integration will follow an eventual consistency model.

Inventory values stored in PostgreSQL may temporarily differ from WooCommerce because synchronization is not instantaneous.

After successful synchronization, the local inventory representation should match the corresponding quantity retrieved from WooCommerce.

Repeated synchronization requests must update existing records instead of creating duplicate records.

External order creation and order status updates must not trigger independent inventory deductions or restorations.

## Data Freshness

The local inventory representation reflects the most recently synchronized data rather than guaranteed real-time inventory.

The system will introduce synchronization metadata, including:

- `last_synced_at`
- `last_sync_attempt_at`
- `sync_status`
- `last_sync_error`

A configurable freshness threshold will determine whether synchronized inventory information should be considered fresh or stale.

An initial freshness threshold of five minutes is proposed for the development environment.

If the threshold is exceeded or synchronization fails, the system must indicate that the displayed inventory information may be outdated.

The last successful synchronization timestamp must not be updated when a synchronization attempt fails.

## API Failure Handling

If the WooCommerce API becomes unavailable:

- Previously synchronized inventory records must remain available.
- Failed synchronization attempts must not overwrite valid inventory values.
- The system must record synchronization failures.
- Inventory freshness indicators must reflect the unavailable or outdated state.
- Transient failures should be handled using controlled retry strategies.
- Authentication and authorization failures should be reported without uncontrolled retries.
- Operations requiring confirmed current inventory must be blocked or deferred until authoritative data becomes available.

After connectivity is restored, the integration service must reconcile local records with WooCommerce.

## Order Lifecycle Management

WooCommerce order statuses will be preserved in the local database and updated during synchronization.

### Pending

The order is awaiting payment.

The order may be stored locally, but fulfillment must not be initiated.

### Processing

The order is awaiting fulfillment.

The order may become eligible for downstream shipping operations after the required business checks.

### On Hold

The order requires additional confirmation.

Automated fulfillment must remain on hold until the relevant conditions are satisfied.

### Completed

The order has completed its fulfillment lifecycle and must be retained for reporting and historical analysis.

### Cancelled

The order has been cancelled.

Pending fulfillment activities must be stopped. Orders already dispatched must be handled through an appropriate operational exception process.

### Refunded

The order has entered a refund-related state.

Refund and return information must be handled according to the relevant business policies.

### Failed

The order has encountered a payment failure or another relevant processing failure.

Fulfillment must not be initiated.

Inventory changes associated with order lifecycle transitions remain the responsibility of WooCommerce. The local integration service must retrieve updated inventory values instead of calculating independent stock movements.

## Consequences

### Positive

- Clear separation of inventory management responsibilities.
- Reduced risk of duplicate inventory deductions.
- Lower synchronization complexity.
- Reduced security exposure through read-only API access.
- More predictable integration behavior.
- Simplified testing and maintenance.
- Easier identification of the authoritative inventory value.

### Negative

- Dependency on WooCommerce availability.
- Temporary inconsistencies caused by synchronization delays.
- Additional API requests and synchronization infrastructure.
- Need for freshness monitoring and failure recovery mechanisms.
- Limited ability to perform independent inventory operations for WooCommerce-managed products.
- Potential architectural changes if centralized multi-channel inventory management becomes necessary.

## Risk Mitigation

The initial implementation will enforce source-based inventory ownership and prevent local order-processing operations from modifying WooCommerce-managed inventory.

The following mechanisms will be introduced in subsequent implementation stages:

- Idempotent product and order synchronization.
- Database-level unique constraints for external identifiers.
- Configurable retry policies with exponential backoff.
- Synchronization timestamps and freshness indicators.
- Structured logging and synchronization monitoring.
- Periodic reconciliation with the authoritative system.
- Webhook-based synchronization supported by periodic API reconciliation.
- Protection against duplicate and out-of-order synchronization events.
- Automated integration tests covering API failures, duplicate records, order status transitions, and inventory consistency.

## Validation Criteria

- Products retrieved from WooCommerce are stored successfully in PostgreSQL.
- Local WooCommerce inventory quantities match the values retrieved during successful synchronization.
- Repeated synchronization does not create duplicate product or order records.
- Imported WooCommerce orders do not trigger additional stock deductions.
- WooCommerce-managed inventory cannot be modified through the local order-processing endpoint.
- Locally managed products continue to support transactional inventory updates.
- Failed API requests do not overwrite previously synchronized inventory values.
- Failed synchronization attempts do not update the last successful synchronization timestamp.
- Outdated inventory information is identified and communicated appropriately.
- Pending orders do not initiate fulfillment operations.
- Changes in WooCommerce order status are reflected in local records.
- Cancelled orders do not trigger independent inventory restoration.
- Inventory consistency is restored after successful synchronization following an API outage.
- Concurrent or out-of-order synchronization events do not overwrite newer inventory data with older information.

Synchronization reliability, data freshness, order lifecycle handling, and inventory ownership rules must be verified through automated integration tests before production deployment.

## Future Considerations

If the system evolves into a centralized inventory platform supporting multiple sales channels, the inventory ownership model may need to be reconsidered.

A centralized inventory authority or bidirectional synchronization approach may be evaluated based on future business requirements, scalability needs, conflict resolution capabilities, and operational constraints.

Any change to the inventory ownership model must be documented in a subsequent Architecture Decision Record.

## References

- WooCommerce Order Statuses: https://woocommerce.com/document/managing-orders/order-statuses/
- WooCommerce REST API Orders: https://developer.woocommerce.com/docs/apis/rest-api/v3/orders/
- WooCommerce Product Settings: https://woocommerce.com/document/configuring-woocommerce-settings/products/