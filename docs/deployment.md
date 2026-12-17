# Single-operator deployment and recovery

## Target topology

Use a dedicated Linux Docker host and a real HTTPS WooCommerce store. The deployment file creates a separate Compose project and PostgreSQL volume. It starts with an empty database on a fresh host. Plan a validated restore before moving existing records. Keep the development Compose files for the local WordPress sandbox.

Only Caddy publishes ports 80 and 443. The dashboard is protected by HTTP Basic authentication over TLS. The only public backend route is POST /webhooks/woocommerce with WooCommerce HMAC verification. API docs, database and worker remain on the private Docker network. Server Actions rely on the authenticated edge. Restrict access to the Docker host and network accordingly.

## Configuration

1. Point a domain at the host and allow inbound TCP 80 and 443. Verify that WooCommerce can reach it.
2. Provision PostgreSQL credentials, read-only WooCommerce REST credentials and a strong webhook secret through the hosting secret manager. Supply WC_BASE_URL as an HTTPS origin. Keep unsigned ping disabled. Validate webhook activation in staging before cutover.
3. Set DASHBOARD_DOMAIN and DASHBOARD_USER. Generate DASHBOARD_PASSWORD_HASH interactively with `docker run --rm -it caddy:2-alpine caddy hash-password`. In a Compose environment file single-quote the entire hash to preserve dollar signs. Store the password separately.
4. Set GROQ_API_KEY only after approving the data transfer. Set SYNC_OPERATOR_TOKEN to a strong random server-side secret to enable the manual sync form. An empty value disables it.
5. Use an environment file outside Git with restricted permissions. Use explicit file paths in Compose commands. The examples below assume the working directory is the project root and Compose variables are already loaded. Avoid printing expanded configuration with credentials.

## Launch and verify

```sh
docker compose -f compose.deploy.yaml config -q
docker compose -f compose.deploy.yaml up -d --build
docker compose -f compose.deploy.yaml ps -a
docker compose -f compose.deploy.yaml logs --tail 50 migrate worker api
docker compose -f compose.deploy.yaml exec -T api python -c "from urllib.request import urlopen; print(urlopen('http://localhost:8000/ready').status)"
```

Verify migration completion, API readiness and worker polling. Visit the dashboard without credentials and confirm the authentication challenge. Then sign in and read an order. Use a signed test delivery from staging and verify inbox acceptance, a completed run and the resulting stock value. Confirm unsigned deliveries return 401. A root-mounted FastAPI endpoint must not be reachable from the public domain. No cross-origin browser API access is required.

## Back up and rehearse recovery

Run on the Linux deployment host. The first command uses a custom-format binary dump. Write to a temporary file, verify its table of contents, then move it to a unique backup path. Keep encrypted copies off-host and monitor age and restore success.

```sh
set -eu
umask 077
mkdir -p backups
backup="backups/inventory-$(date -u +%Y%m%dT%H%M%SZ).dump"
docker compose -f compose.deploy.yaml exec -T db sh -ec 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$backup.partial"
docker compose -f compose.deploy.yaml exec -T db pg_restore --list < "$backup.partial" > /dev/null
mv "$backup.partial" "$backup"
```

Restore into a newly created scratch database on a **separate staging instance**. Use a unique database name. Stop on the first error. Leave the restored database available for operator inspection.

```sh
set -eu
drill_db="restore_drill_$(date -u +%Y%m%d%H%M%S)"
docker compose -f compose.deploy.yaml exec -T db sh -ec 'createdb -U "$POSTGRES_USER" "$1"' sh "$drill_db"
docker compose -f compose.deploy.yaml exec -T db sh -ec 'pg_restore --exit-on-error --single-transaction --no-owner -U "$POSTGRES_USER" -d "$1"' sh "$drill_db" < "$backup"
docker compose -f compose.deploy.yaml exec -T db sh -ec 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1" -c "SELECT version_num FROM alembic_version" -c "SELECT count(*) FROM orders"' sh "$drill_db"
```

Compare restored counts, representative order lines and webhook state with the backup snapshot. Record elapsed restore time. PostgreSQL data recovery does not restore WordPress, WooCommerce, DNS or secrets. Back these up with their respective owners.

## Operations and release gates

- Poll API readiness and container restarts. Alert on repeated worker errors, old due events, failed runs, prolonged started runs and stale backups. Configure notification destinations and verify a test alert.
- A single API process limits assistant usage to 20 queries per minute. Scaling requires a shared rate limiter. Audit messages identify tool and prompt version without storing question text. Use separate identities, roles and durable audit retention before multi-operator use.
- Back up before a schema release. Review Alembic revisions, run CI and rehearse migrations on a restored copy. Roll application code back only after checking schema compatibility.
- Test forced worker termination and host recovery on staging. A forced stop can leave a run marked started. The event inbox remains eligible for reprocessing after transaction rollback.
- Run an independent security review, verify TLS renewal, rotation procedures, provider data policies and alert delivery before accepting production traffic.
