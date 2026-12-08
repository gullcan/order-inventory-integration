import type { DashboardSummary } from "@/types/dashboard";

import type {
    InventoryPage,
    InventoryProduct,
    InventoryQuery,
} from "@/types/inventory";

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