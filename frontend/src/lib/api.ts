import type { DashboardSummary } from "@/types/dashboard";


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


export async function getDashboardSummary():
  Promise<DashboardSummary> {

  const baseUrl = process.env.API_BASE_URL;

  if (!baseUrl) {
    throw new Error("API_BASE_URL is not configured");
  }

  const response = await fetch(
    `${baseUrl}/dashboard/summary`,
    {
      cache: "no-store",
      signal: AbortSignal.timeout(10000),
    }
  );

  if (!response.ok) {
    throw new Error(
      `Dashboard API failed: ${response.status}`
    );
  }

  const data: unknown = await response.json();

  if (!isDashboardSummary(data)) {
    throw new Error("Invalid dashboard response");
  }

  return data;
}