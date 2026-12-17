import type { DashboardSummary } from "@/types/dashboard";

import type {
    InventoryPage,
    InventoryProduct,
    InventoryQuery,
} from "@/types/inventory";

import type {
    DashboardOrder,
    DashboardOrderItem,
    OrdersPage,
    OrdersQuery,
} from "@/types/orders";

import type {
    DashboardWebhookEvent,
    WebhookEventsPage,
    WebhookStatus,
} from "@/types/webhook-events";


function isDashboardSummary(
  value: unknown
): value is DashboardSummary {

  if (typeof value !== "object" || value === null) {
    return false;
  }

  const data = value as Record<string, unknown>;

  const keys = [
    "total_products",
    "total_orders",
    "total_events",
    "processed_events",
    "pending_events",
    "failed_events",
  ];

  return keys.every((key) => {
    const number = data[key];

    return (
      typeof number === "number" &&
      Number.isSafeInteger(number) &&
      number >= 0
    );
  });
}


async function fetchDashboardJson(path: string): Promise<unknown> {
    const baseUrl = process.env.API_BASE_URL;

    if (!baseUrl) {
        throw new Error("API_BASE_URL is not configured");
    }

    const response = await fetch(`${baseUrl}${path}`, {
        cache: "no-store",
        signal: AbortSignal.timeout(10000),
    });

    if (!response.ok) {
        throw new Error(`Dashboard API failed: ${response.status}`);
    }

    return response.json();
}

export async function getDashboardSummary(): Promise<DashboardSummary> {
    const data = await fetchDashboardJson("/dashboard/summary");

    if (!isDashboardSummary(data)) {
        throw new Error("Invalid dashboard response");
    }

    return data;
}

function isInventoryProduct(value: unknown): value is InventoryProduct {
    if (typeof value !== "object" || value === null) {
        return false;
    }

    const row = value as Record<string, unknown>;

    return (
        Number.isSafeInteger(row.id) &&
        typeof row.name === "string" &&
        (row.sku === null || typeof row.sku === "string") &&
        typeof row.stock_quantity === "number" &&
        Number.isSafeInteger(row.stock_quantity) &&
        row.stock_quantity >= 0 &&
        typeof row.source === "string" &&
        (row.external_product_id === null ||
            Number.isSafeInteger(row.external_product_id))
    );
}

export async function getInventoryPage(
    query: InventoryQuery,
): Promise<InventoryPage> {
    const params = new URLSearchParams({
        page: String(query.page),
    });

    if (query.q) params.set("q", query.q);
    if (query.source) params.set("source", query.source);

    const data = await fetchDashboardJson(`/dashboard/products?${params}`);

    if (typeof data !== "object" || data === null) {
        throw new Error("Invalid inventory response");
    }

    const result = data as Record<string, unknown>;

    if (
        !Array.isArray(result.items) ||
        !result.items.every(isInventoryProduct) ||
        typeof result.has_next !== "boolean"
    ) {
        throw new Error("Invalid inventory response");
    }

    return { items: result.items, has_next: result.has_next };
}

function isRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isOrderItem(value: unknown): value is DashboardOrderItem {
    return (
        isRecord(value) &&
        Number.isSafeInteger(value.line_number) &&
        Number.isSafeInteger(value.product_id) &&
        typeof value.product_name === "string" &&
        typeof value.quantity === "number" &&
        Number.isSafeInteger(value.quantity) &&
        value.quantity > 0
    );
}

function isDashboardOrder(value: unknown): value is DashboardOrder {
    return (
        isRecord(value) &&
        Number.isSafeInteger(value.order_id) &&
        Number.isSafeInteger(value.external_order_id) &&
        typeof value.source === "string" &&
        typeof value.status === "string" &&
        (value.total === null || typeof value.total === "string") &&
        (value.currency === null || typeof value.currency === "string") &&
        typeof value.created_at === "string" &&
        Number.isFinite(Date.parse(value.created_at)) &&
        Array.isArray(value.items) &&
        value.items.every(isOrderItem)
    );
}

export async function getOrdersPage(query: OrdersQuery): Promise<OrdersPage> {
    const params = new URLSearchParams({ page: String(query.page) });

    if (query.source) params.set("source", query.source);
    if (query.status) params.set("status", query.status);

    const data = await fetchDashboardJson(`/dashboard/orders?${params}`);

    if (
        !isRecord(data) ||
        !Array.isArray(data.items) ||
        !data.items.every(isDashboardOrder) ||
        typeof data.has_next !== "boolean"
    ) {
        throw new Error("Invalid orders response");
    }

    return { items: data.items, has_next: data.has_next };
}

export function isWebhookStatus(value: unknown): value is WebhookStatus {
    return value === "pending" || value === "processed" || value === "failed";
}

function isTimestamp(value: unknown): value is string {
    return typeof value === "string" && Number.isFinite(Date.parse(value));
}

function isWebhookEvent(value: unknown): value is DashboardWebhookEvent {
    return (
        isRecord(value) &&
        typeof value.id === "string" &&
        /^\d+$/.test(value.id) &&
        typeof value.resource_id === "string" &&
        /^\d+$/.test(value.resource_id) &&
        typeof value.topic === "string" &&
        isWebhookStatus(value.status) &&
        typeof value.attempt_count === "number" &&
        Number.isSafeInteger(value.attempt_count) &&
        value.attempt_count >= 0 &&
        (value.last_error === null || typeof value.last_error === "string") &&
        isTimestamp(value.received_at) &&
        (value.processed_at === null || isTimestamp(value.processed_at)) &&
        (value.next_attempt_at === null || isTimestamp(value.next_attempt_at))
    );
}

export async function getWebhookEventsPage(
    status: WebhookStatus | undefined,
    page: number,
): Promise<WebhookEventsPage> {
    const params = new URLSearchParams({ page: String(page) });
    if (status) params.set("status", status);

    const data = await fetchDashboardJson(`/dashboard/webhook-events?${params}`);

    if (
        !isRecord(data) ||
        !Array.isArray(data.items) ||
        !data.items.every(isWebhookEvent) ||
        typeof data.has_next !== "boolean"
    ) {
        throw new Error("Invalid webhook events response");
    }

    return { items: data.items, has_next: data.has_next };
}


type SyncRun = {
    id: number;
    trigger: "manual" | "webhook";
    webhook_event_id: number | null;
    status: "started" | "succeeded" | "failed";
    started_at: string;
    finished_at: string | null;
    products_synchronized: number | null;
    orders_synchronized: number | null;
    order_items_synchronized: number | null;
    error_type: string | null;
};

function isNullableCount(value: unknown): boolean {
    return value === null || (typeof value === "number" && Number.isSafeInteger(value) && value >= 0);
}

function isSyncRun(value: unknown): value is SyncRun {
    return isRecord(value) &&
        Number.isSafeInteger(value.id) &&
        (value.trigger === "manual" || value.trigger === "webhook") &&
        (value.webhook_event_id === null || Number.isSafeInteger(value.webhook_event_id)) &&
        (value.status === "started" || value.status === "succeeded" || value.status === "failed") &&
        isTimestamp(value.started_at) &&
        (value.finished_at === null || isTimestamp(value.finished_at)) &&
        isNullableCount(value.products_synchronized) &&
        isNullableCount(value.orders_synchronized) &&
        isNullableCount(value.order_items_synchronized) &&
        (value.error_type === null || typeof value.error_type === "string");
}

export async function getSyncRuns(): Promise<SyncRun[]> {
    const data = await fetchDashboardJson("/dashboard/sync-runs");
    if (!Array.isArray(data) || !data.every(isSyncRun)) {
        throw new Error("Invalid synchronization history response");
    }
    return data;
}
