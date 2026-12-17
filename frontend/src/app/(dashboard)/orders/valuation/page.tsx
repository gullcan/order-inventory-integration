import Link from "next/link";

type Valuation = {
    original_total: string; currency: string; euro_total: string;
    effective_date: string; order_date: string; rate: string;
};

export default async function ValuationPage({ searchParams }: PageProps<"/orders/valuation">) {
    const { order } = await searchParams;
    let quote: Valuation | null = null;
    if (typeof order === "string" && /^\d{1,19}$/.test(order)) {
        try {
            const response = await fetch(`${process.env.API_BASE_URL}/dashboard/orders/${order}/valuation`, {
                cache: "no-store", signal: AbortSignal.timeout(12000),
            });
            if (response.ok) quote = await response.json();
        } catch {
            // The original order remains available during a provider outage.
        }
    }
    return (
        <main className="min-h-screen bg-slate-100 p-6 text-slate-900 md:p-10">
            <Link href="/orders" className="text-indigo-700 underline">Orders</Link>
            <h1 className="my-5 text-3xl font-bold">Order valuation</h1>
            {quote ? <section className="max-w-xl space-y-3 rounded-xl bg-white p-6">
                <h2 className="text-xl font-semibold">Order #{order} · {quote.euro_total} EUR</h2>
                <p>Original total: {quote.original_total} {quote.currency} on {quote.order_date} (UTC).</p>
                <p>{quote.currency === "EUR" ? "Order recorded in EUR." :
                    `Frankfurter reference rate on ${quote.effective_date}: 1 ${quote.currency} = ${quote.rate} EUR.`}</p>
                <p className="text-sm text-slate-600">Reporting estimate. The original invoice amount is preserved.</p>
            </section> : <p role="status">A historical valuation is unavailable for this order.</p>}
        </main>
    );
}
