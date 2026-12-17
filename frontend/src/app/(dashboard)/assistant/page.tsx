"use client";

import { useActionState, useState } from "react";
import { askAssistant, type QueryState } from "./actions";

export default function AssistantPage() {
    const [question, setQuestion] = useState("");
    const [state, submit, pending] = useActionState<QueryState, FormData>(askAssistant, {});

    return (
        <main className="min-h-screen bg-slate-100 p-6 text-slate-900 md:p-10">
            <h1 className="text-3xl font-bold tracking-tight">AI Operations Assistant</h1>
            <p className="mt-2 max-w-3xl text-slate-600">Ask about stock changes, pending orders, synchronization runs or failed webhooks. Each question and its selected records are sent to Groq.</p>
            <form action={submit} className="my-6 grid max-w-3xl gap-3">
                <label htmlFor="question" className="font-medium">Operations question</label>
                <textarea id="question" name="question" required maxLength={1000} rows={3}
                    value={question} onChange={(event) => setQuestion(event.target.value)}
                    placeholder="Show the latest failed webhook event."
                    className="rounded-lg border border-slate-300 bg-white p-3" />
                <button type="submit" disabled={pending || !question.trim()}
                    className="justify-self-start rounded-lg bg-indigo-600 px-4 py-2 font-medium text-white disabled:opacity-50">
                    {pending ? "Checking…" : "Ask assistant"}
                </button>
            </form>
            {pending && <p role="status">Retrieving an answer…</p>}
            {!pending && state.error && <p role="alert" className="text-red-700">{state.error}</p>}
            {!pending && state.reply && (
                <section aria-live="polite" className="max-w-3xl rounded-xl border border-slate-200 bg-white p-6">
                    <h2 className="font-semibold">{state.question}</h2>
                    <p className="mt-3 whitespace-pre-wrap break-words">{state.reply.answer}</p>
                    {state.reply.references.length > 0 && (
                        <div className="mt-5 border-t border-slate-200 pt-4">
                            <h3 className="text-sm font-semibold">Source records</h3>
                            <ul className="mt-1 space-y-1 text-sm">
                                {state.reply.references.map((ref) => (
                                    <li key={ref.event_id}>Webhook #{ref.event_id} · {ref.topic} · Resource {ref.resource_id}</li>
                                ))}
                            </ul>
                        </div>
                    )}
                </section>
            )}
        </main>
    );
}
