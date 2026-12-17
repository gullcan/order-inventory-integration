"use client";

import { useActionState } from "react";
import { synchronize } from "./actions";

export default function SyncButton() {
    const [message, action, pending] = useActionState(synchronize, "");
    return (
        <form action={action} className="mb-6 flex items-center gap-4">
            <button disabled={pending} className="rounded-lg bg-indigo-600 px-4 py-2 text-white disabled:opacity-50">
                {pending ? "Synchronizing…" : "Synchronize WooCommerce"}
            </button>
            <span role="status">{message}</span>
        </form>
    );
}
