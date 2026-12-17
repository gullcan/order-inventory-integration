"use server";

import { revalidatePath } from "next/cache";

export async function synchronize(): Promise<string> {
    const base = process.env.API_BASE_URL;
    const token = process.env.SYNC_OPERATOR_TOKEN;
    if (!base || !token) return "Manual synchronization is disabled.";
    try {
        const response = await fetch(`${base}/dashboard/sync-runs`, {
            method: "POST",
            headers: { "X-Sync-Token": token },
            signal: AbortSignal.timeout(120000),
        });
        revalidatePath("/synchronization");
        if (response.status === 409) return "Another synchronization is running.";
        if (!response.ok) return `Synchronization failed (HTTP ${response.status}). Check the run history.`;
        return "Synchronization completed.";
    } catch {
        return "The outcome is unknown. Refresh the run history before retrying.";
    }
}
