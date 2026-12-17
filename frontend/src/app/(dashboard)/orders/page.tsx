import Link from "next/link";

import { getOrdersPage } from "@/lib/api";
import type { DashboardOrder, OrdersQuery } from "@/types/orders";

type SearchParams = Record<string, string | string[] | undefined>;

const dateFormat = new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "UTC",
});

function first(value: string | string[] | undefined): string {
    return Array.isArray(value) ? value[0] ?? "" : value ?? "";
}

function readQuery(params: SearchParams): OrdersQuery {
    const source = first(params.source);
    const page = Number(first(params.page));

    return {
        source: source === "woocommerce" || source === "local" ? source : "",
        status: first(params.status).trim().slice(0, 30),
        page: Number.isSafeInteger(page) && page >= 1 && page <= 1_000_000
            ? page
            : 1,
    };
}

function pageHref(query: OrdersQuery, page: number): string {
    const params = new URLSearchParams({ page: String(page) });

    if (query.source) params.set("source", query.source);
    if (query.status) params.set("status", query.status);

    return `/orders?${params}`;
}

function displayTotal(order: DashboardOrder): string {
    if (order.total === null) return "—";
    return order.currency ? `${order.total} ${order.currency}` : order.total;
}

function OrderItems({ items }: { items: DashboardOrder["items"] }) {
    if (items.length === 0) {
        return <span className="text-slate-500">No items</span>;
    }

    return (
        <details>
            <summary className="cursor-pointer font-medium text-indigo-700">
                Items ({items.length})
            </summary>
            <ul className="mt-2 space-y-1">
                {items.map((item) => (
                    <li key={item.line_number}>
                        {item.product_name} × {item.quantity}
                    </li>
                ))}
            </ul>
        </details>
    );
}

export default async function Orders({
    searchParams,
}: {
    searchParams: Promise<SearchParams>;
}) {
    const query = readQuery(await searchParams);
    const result = await getOrdersPage(query);
    const canReset = Boolean(query.source || query.status || query.page > 1);

    return (
        <main className="min-h-screen bg-slate-100 p-6 text-slate-900 md:p-10">
            <h1 className="mb-6 text-3xl font-bold tracking-tight">Orders</h1>

            <form
                action="/orders"
                method="get"
                className="mb-6 flex flex-wrap items-end gap-4"
            >
                <label className="grid gap-1 text-sm font-medium">
                    Source
                    <select
                        name="source"
                        defaultValue={query.source}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-2"
                    >
                        <option value="">All sources</option>
                        <option value="local">Local</option>
                        <option value="woocommerce">WooCommerce</option>
                    </select>
                </label>

                <label className="grid gap-1 text-sm font-medium">
                    Order status
                    <input
                        name="status"
                        type="search"
                        maxLength={30}
                        defaultValue={query.status}
                        placeholder="e.g. processing"
                        className="rounded-lg border border-slate-300 bg-white px-3 py-2"
                    />
                </label>

                <button
                    type="submit"
                    className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
                >
                    Apply filters
                </button>

                {canReset && (
                    <Link href="/orders" className="py-2 text-sm text-indigo-700 underline">
                        Reset
                    </Link>
                )}
            </form>

            {result.items.length === 0 ? (
                <section className="rounded-xl border border-slate-200 bg-white p-6">
                    <h2 className="font-semibold">No orders found</h2>
                    <p className="mt-1 text-sm text-slate-600">
                        {canReset
                            ? "Reset the filters to return to the first page."
                            : "No orders are available yet."}
                    </p>
                </section>
            ) : (
                <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
                    <table className="w-full text-left text-sm">
                        <caption className="sr-only">Orders and line items</caption>
                        <thead className="border-b border-slate-200 bg-slate-50">
                            <tr>
                                {[
                                    "Internal ID",
                                    "External ID",
                                    "Source",
                                    "Status",
                                    "Total",
                                    "Created (UTC)",
                                    "Items",
                                ].map((label) => (
                                    <th key={label} scope="col" className="px-4 py-3">
                                        {label}
                                    </th>
                                ))}
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                            {result.items.map((order) => (
                                <tr key={order.order_id} className="align-top">
                                    <th scope="row" className="px-4 py-3">
                                        {order.order_id}
                                    </th>
                                    <td className="px-4 py-3">{order.external_order_id}</td>
                                    <td className="px-4 py-3">{order.source}</td>
                                    <td className="px-4 py-3">{order.status}</td>
                                    <td className="whitespace-nowrap px-4 py-3">
                                        {displayTotal(order)}
                                        {order.total !== null && order.currency && (
                                            <Link prefetch={false} href={`/orders/valuation?order=${order.order_id}`}
                                                className="ml-2 text-indigo-700 underline">EUR estimate</Link>
                                        )}
                                    </td>
                                    <td className="whitespace-nowrap px-4 py-3">
                                        <time dateTime={order.created_at}>
                                            {dateFormat.format(new Date(order.created_at))}
                                        </time>
                                    </td>
                                    <td className="min-w-40 px-4 py-3">
                                        <OrderItems items={order.items} />
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            <nav aria-label="Order pages" className="mt-5 flex items-center gap-4 text-sm">
                {query.page > 1 && (
                    <Link
                        href={pageHref(query, query.page - 1)}
                        className="text-indigo-700 underline"
                    >
                        Previous
                    </Link>
                )}
                <span>Page {query.page}</span>
                {result.has_next && query.page < 1_000_000 && (
                    <Link
                        href={pageHref(query, query.page + 1)}
                        className="text-indigo-700 underline"
                    >
                        Next
                    </Link>
                )}
            </nav>
        </main>
    );
}
