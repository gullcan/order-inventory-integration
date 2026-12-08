import Link from "next/link";

import { getWebhookEventsPage, isWebhookStatus } from "@/lib/api";
import type { WebhookStatus } from "@/types/webhook-events";

type SearchParams = Record<string, string | string[] | undefined>;

const statusLabels: Record<WebhookStatus, string> = {
    pending: "Pending",
    processed: "Processed",
    failed: "Failed",
};

const statusColors: Record<WebhookStatus, string> = {
    pending: "text-amber-800",
    processed: "text-emerald-700",
    failed: "text-red-700",
};

const utcFormat = new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "medium",
    timeZone: "UTC",
});

function first(value: string | string[] | undefined): string | undefined {
    return Array.isArray(value) ? value[0] : value;
}

function eventsHref(status: WebhookStatus | undefined, page: number): string {
    const params = new URLSearchParams({ page: String(page) });
    if (status) params.set("status", status);
    return `/integrations?${params}`;
}

function Timestamp({ value }: { value: string | null }) {
    if (value === null) return <>—</>;

    return (
        <time dateTime={value} className="whitespace-nowrap">
            {utcFormat.format(new Date(value))}
        </time>
    );
}

export default async function WebhookEvents({
    searchParams,
}: {
    searchParams: Promise<SearchParams>;
}) {
    const params = await searchParams;
    const rawStatus = first(params.status);
    const status = isWebhookStatus(rawStatus) ? rawStatus : undefined;
    const rawPage = Number(first(params.page));
    const page = Number.isSafeInteger(rawPage) && rawPage >= 1 && rawPage <= 1_000_000
        ? rawPage
        : 1;

    const result = await getWebhookEventsPage(status, page);

    return (
        <main className="min-h-screen bg-slate-100 p-6 text-slate-900 md:p-10">
            <h1 className="mb-6 text-3xl font-bold tracking-tight">Webhook Events</h1>

            <nav aria-label="Filter by processing status" className="mb-6 flex flex-wrap gap-2">
                {([undefined, "pending", "processed", "failed"] as const).map((option) => (
                    <Link
                        key={option ?? "all"}
                        href={option ? eventsHref(option, 1) : "/integrations"}
                        aria-current={option === status ? "page" : undefined}
                        className={`rounded-lg px-4 py-2 text-sm font-medium ${
                            option === status
                                ? "bg-indigo-600 text-white"
                                : "border border-slate-300 bg-white text-slate-700"
                        }`}
                    >
                        {option ? statusLabels[option] : "All"}
                    </Link>
                ))}
            </nav>

            {result.items.length === 0 ? (
                <section className="rounded-xl border border-slate-200 bg-white p-6">
                    <h2 className="font-semibold">No webhook events found</h2>
                    {(status || page > 1) && (
                        <Link href="/integrations" className="mt-2 inline-block text-indigo-700 underline">
                            View all events
                        </Link>
                    )}
                </section>
            ) : (
                <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
                    <table className="w-full text-left text-sm">
                        <caption className="sr-only">Webhook event processing history</caption>
                        <thead className="border-b border-slate-200 bg-slate-50">
                            <tr>
                                {["Event ID", "Topic", "Resource ID", "Status", "Attempts", "Received (UTC)", "Processing"].map(
                                    (label) => (
                                        <th key={label} scope="col" className="px-4 py-3">
                                            {label}
                                        </th>
                                    ),
                                )}
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                            {result.items.map((event) => (
                                <tr key={event.id} className="align-top">
                                    <th scope="row" className="px-4 py-3">{event.id}</th>
                                    <td className="px-4 py-3">{event.topic}</td>
                                    <td className="px-4 py-3">{event.resource_id}</td>
                                    <td className={`px-4 py-3 font-medium ${statusColors[event.status]}`}>
                                        {statusLabels[event.status]}
                                    </td>
                                    <td className="px-4 py-3">{event.attempt_count}</td>
                                    <td className="px-4 py-3"><Timestamp value={event.received_at} /></td>
                                    <td className="min-w-52 px-4 py-3">
                                        <details>
                                            <summary className="cursor-pointer text-indigo-700">
                                                Details
                                            </summary>
                                            <dl className="mt-2 space-y-2">
                                                <div>
                                                    <dt className="text-slate-500">Last error</dt>
                                                    <dd>{event.last_error ?? "—"}</dd>
                                                </div>
                                                <div>
                                                    <dt className="text-slate-500">Processed (UTC)</dt>
                                                    <dd><Timestamp value={event.processed_at} /></dd>
                                                </div>
                                                {event.status === "pending" && (
                                                    <div>
                                                        <dt className="text-slate-500">Eligible from (UTC)</dt>
                                                        <dd><Timestamp value={event.next_attempt_at} /></dd>
                                                    </div>
                                                )}
                                            </dl>
                                        </details>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            <nav aria-label="Event pages" className="mt-5 flex items-center gap-4 text-sm">
                {page > 1 && (
                    <Link href={eventsHref(status, page - 1)} className="text-indigo-700 underline">
                        Previous
                    </Link>
                )}
                <span>Page {page}</span>
                {result.has_next && page < 1_000_000 && (
                    <Link href={eventsHref(status, page + 1)} className="text-indigo-700 underline">
                        Next
                    </Link>
                )}
            </nav>
        </main>
    );
}