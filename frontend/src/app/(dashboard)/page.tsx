import StatCard from "@/components/dashboard/StatCard";
import { getDashboardSummary } from "@/lib/api";
import Link from "next/link";

export default async function Home() {

    const summary = await getDashboardSummary();

const stats = [
    {
        title: "Products",
        value: summary.total_products,
        description: "Local and external products",
    },
    {
        title: "Orders",
        value: summary.total_orders,
        description: "Local and external orders",
    },
    {
        title: "Webhook Events",
        value: summary.total_events,
        description: "Received integration events",
    },
    {
        title: "Processed Events",
        value: summary.processed_events,
        description: "Successfully processed",
        variant: "success" as const,
    },
    {
        title: "Pending Events",
        value: summary.pending_events,
        description: "Waiting for processing",
    },
    {
        title: "Failed Events",
        value: summary.failed_events,
        description: "Events that exhausted all retry attempts",
        variant: "danger" as const,
    },
];
    return (
        <main className="min-h-screen bg-slate-100 p-6 text-slate-900 md:pp-10">
            <header className="mb-10">
                <p className="text-sm font-semibold uppercase tracking-widest text-indigo-600">
                NovaCommerce
                </p>

                <h1 className="mt-3 text-3xl font-bold tracking-tigh md:text-4xl">
                    Operations Overview
                </h1>
                <p className="mt-2 text-slate-500">
                    Monitor inventory, orders and integration activity.
                </p>
            </header>

            <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">

                {stats.map((stat) => (
                
                <StatCard
                key={stat.title}
                title={stat.title}
                value={stat.value}
                description={stat.description}
                variant={stat.variant}
                />
                ))}
            </section>
            <section className="mt-8 rounded-xl border border-slate-200 bg-white p-6">

                <Link
                    href="/integrations?status=failed"
                    className="mt-4 inline-block text-sm font-medium text-indigo-700 underline"
                >
                    View failed webhook events
                </Link>

                <h2 className="text-lg font-semibold">
                    Integration Infrastructure
                </h2>

                <p className="mt-2 text-sm text-slate-500">
                    WooCommerce REST API, persistent event inbox
                    and background synchronization.
                </p>
            </section>
        </main>
    );
}