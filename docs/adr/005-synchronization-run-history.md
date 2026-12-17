# ADR-005: Persist synchronization run history

## Status

Accepted

## Context

The manual CLI and the webhook worker share one WooCommerce synchronization service.
Operators need the outcome and counts of individual attempts, including retries.

## Decision

Commit a start record before acquiring the existing advisory lock. Commit success and
processed counts in the same transaction as the synchronized data. After a rollback,
record the exception class in a separate transaction and propagate the original error.
Store the triggering event ID as a correlation value. A foreign key check from the
separate session could wait on the event row already locked by the calling worker.

## Alternatives

Webhook timestamps omit manual runs and individual retries. A single transaction for
all history would erase the failure record on rollback. Logs alone would require a
separate queryable store for the dashboard.

## Consequences

A process crash or database outage can leave a start record without an outcome.
Counts include existing records processed by upserts. Historical attempts cannot
be reconstructed. Event correlation has no database-enforced foreign key. The
dashboard exposes the latest 20 records. Manual runs use the CLI or the operator-enabled dashboard action.
