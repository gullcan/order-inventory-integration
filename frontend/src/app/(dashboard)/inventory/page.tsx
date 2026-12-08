import Link from "next/link";

import { getInventoryPage } from "@/lib/api";
import type { InventoryQuery } from "@/types/inventory";

type SearchParams = Record<string, string | string[] | undefined>;

function firstValue(value: string | string[] | undefined): string {
    return Array.isArray(value) ? value[0] ?? "" : value ?? "";
}

function readQuery(params: SearchParams): InventoryQuery {
    const source = firstValue(params.source);
    const page = Number(firstValue(params.page));

    return {
        q: firstValue(params.q).trim().slice(0, 100),
        source: source === "local" || source === "woocommerce" ? source : "",
        page: Number.isSafeInteger(page) && page >= 1 && page <= 1_000_000
            ? page
            : 1,
    };
}

function pageHref(query: InventoryQuery, page: number): string {
    const params = new URLSearchParams({ page: String(page) });

    if (query.q) params.set("q", query.q);
    if (query.source) params.set("source", query.source);

    return `/inventory?${params}`;
}

export default async function Inventory({
    searchParams,
}: {
    searchParams: Promise<SearchParams>;
}) {
    const query = readQuery(await searchParams);
    const result = await getInventoryPage(query);

    return (
        <main className="min-h-screen bg-slate-100 p-6 text-slate-900 md:p-10">
            <h1 className="mb-6 text-3xl font-bold tracking-tight">Inventory</h1>

            <form
                action="/inventory"
                method="get"
                className="mb-6 flex flex-wrap items-end gap-4"
            >
                <label className="grid gap-1 text-sm font-medium">
                    Product name or SKU
                    <input
                        type="search"
                        name="q"
                        maxLength={100}
                        defaultValue={query.q}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-2"
                    />
                </label>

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

                <button
                    type="submit"
                    className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
                >
                    Apply filters
                </button>

                {(query.q || query.source || query.page > 1) && (
                    <Link
                        href="/inventory"
                        className="py-2 text-sm font-medium text-indigo-700 underline"
                    >
                        Reset
                    </Link>
                )}
            </form>

            {result.items.length === 0 ? (
                <section className="rounded-xl border border-slate-200 bg-white p-6">
                    <h2 className="font-semibold">No products found</h2>
                    <p className="mt-1 text-sm text-slate-600">
                        {query.page > 1
                            ? "There are no products on this page."
                            : query.q || query.source
                                ? "Try another search or clear the filters."
                                : "No products are available in inventory yet."}
                    </p>
                </section>
            ) : (
                <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
                    <table className="w-full text-left text-sm">
                        <caption className="sr-only">Product inventory</caption>
                        <thead className="border-b border-slate-200 bg-slate-50">
                            <tr>
                                {["Product", "SKU", "Stock", "Source", "External ID"].map(
                                    (label) => (
                                        <th key={label} scope="col" className="px-4 py-3">
                                            {label}
                                        </th>
                                    ),
                                )}
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                            {result.items.map((product) => (
                                <tr key={product.id}>
                                    <th scope="row" className="px-4 py-3 font-medium">
                                        {product.name}
                                    </th>
                                    <td className="px-4 py-3">{product.sku ?? "—"}</td>
                                    <td className="px-4 py-3 tabular-nums">
                                        {product.stock_quantity}
                                    </td>
                                    <td className="px-4 py-3">{product.source}</td>
                                    <td className="px-4 py-3">
                                        {product.external_product_id ?? "—"}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            <nav
                aria-label="Inventory pages"
                className="mt-5 flex items-center gap-4 text-sm"
            >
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