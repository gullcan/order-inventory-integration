import { getSyncRuns } from "@/lib/api";
import SyncButton from "./SyncButton";

const utcFormat = new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "medium",
    timeZone: "UTC",
});

function timestamp(value: string | null) {
    return value ? <time dateTime={value}>{utcFormat.format(new Date(value))}</time> : "—";
}

export default async function Synchronization() {
    const runs = await getSyncRuns();
    return (
        <main className="min-h-screen bg-slate-100 p-6 text-slate-900 md:p-10">
            <h1 className="mb-6 text-3xl font-bold tracking-tight">Synchronization</h1>
            {process.env.SYNC_OPERATOR_TOKEN && <SyncButton />}
            {runs.length === 0 ? (
                <p className="rounded-xl border border-slate-200 bg-white p-6">
                    No synchronization runs recorded yet.
                </p>
            ) : (
                <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
                    <table className="w-full whitespace-nowrap text-left text-sm">
                        <caption className="p-4 text-left font-medium">Latest 20 runs · Times in UTC</caption>
                        <thead className="border-y border-slate-200 bg-slate-50">
                            <tr>
                                {["Run", "Trigger", "Outcome", "Started", "Finished", "Products", "Orders", "Order items", "Error type"].map(
                                    (label) => <th key={label} scope="col" className="px-4 py-3">{label}</th>,
                                )}
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                            {runs.map((run) => (
                                <tr key={run.id} className="[&>*]:px-4 [&>*]:py-3">
                                    <th scope="row">{run.id}</th>
                                    <td>{run.trigger === "manual" ? "Manual" : `Webhook #${run.webhook_event_id}`}</td>
                                    <td>{run.status === "started" ? "Awaiting outcome" : run.status}</td>
                                    <td>{timestamp(run.started_at)}</td>
                                    <td>{timestamp(run.finished_at)}</td>
                                    <td>{run.products_synchronized ?? "—"}</td>
                                    <td>{run.orders_synchronized ?? "—"}</td>
                                    <td>{run.order_items_synchronized ?? "—"}</td>
                                    <td>{run.error_type ?? "—"}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </main>
    );
}
