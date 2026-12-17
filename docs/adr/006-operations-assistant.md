# ADR-006 · Bounded read-only operations assistant

## Decision
The FastAPI service owns the prompt, allowlisted tool schemas, argument validation and database sessions. Groq selects at most one tool. The backend correlates its result with the provider call ID before requesting the final Turkish answer. Webhook citations are assembled from local records.

## Alternatives and consequences
A SQL-generating agent would require query-level isolation, validation and cost controls. Retrieval over documents would introduce indexing and freshness work for facts already stored in relational columns. The bounded dispatcher supports a smaller question set and makes authorization, reproducibility and cost easier to test. Free-text generation can still introduce incorrect claims. Production evaluation must check facts and attribution in addition to term presence. Provider failures surface to the caller and operational data requires an approved processing policy.
