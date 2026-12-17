# ADR-007 · Historical EUR reporting for orders

## Decision
Fetch a historical FX reference from the Frankfurter v1 API only when an operator opens an order valuation. Send the currency and UTC date, retain the provider's effective date and round the derived EUR amount to cents using decimal arithmetic. EUR orders require no network lookup.

## Alternatives and trade-offs
Using today's rate would make a historical report drift. Persisting every quote would support immutable reporting but introduce rate ingestion and migrations. On-demand valuation avoids storing another source of truth and leaves invoice totals untouched. Provider corrections, missing currencies and outages may affect the estimate. Financial settlement needs a separate contractual rate. Carrier fulfillment remains an independent feature with different credentials and business semantics.

[Provider contract](https://frankfurter.dev/v1/)
