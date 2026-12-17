"use server";

type Reference = { event_id: string; topic: string; resource_id: string };
type Reply = { answer: string; tool_name: string | null; references: Reference[] };
export type QueryState = { reply?: Reply; error?: string; question?: string };

function isReference(value: unknown): value is Reference {
    return typeof value === "object" && value !== null &&
        "event_id" in value && typeof value.event_id === "string" &&
        "topic" in value && typeof value.topic === "string" &&
        "resource_id" in value && typeof value.resource_id === "string";
}

function isReply(value: unknown): value is Reply {
    return typeof value === "object" && value !== null &&
        "answer" in value && typeof value.answer === "string" && !!value.answer.trim() &&
        "tool_name" in value && (value.tool_name === null || typeof value.tool_name === "string") &&
        "references" in value && Array.isArray(value.references) && value.references.every(isReference);
}

export async function askAssistant(_previous: QueryState, form: FormData): Promise<QueryState> {
    const input = form.get("question");
    const question = typeof input === "string" ? input.trim() : "";
    if (!question || question.length > 1000) {
        return { error: "Enter a question between 1 and 1,000 characters." };
    }

    const base = process.env.API_BASE_URL;
    if (!base) return { error: "The backend address is not configured." };
    try {
        const response = await fetch(`${base}/assistant/query`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question }),
            cache: "no-store",
            signal: AbortSignal.timeout(75000),
        });
        if (!response.ok) return { error: `Assistant request failed (HTTP ${response.status}).` };
        const reply: unknown = await response.json();
        if (!isReply(reply)) return { error: "The backend returned an invalid reply." };
        return { reply, question };
    } catch {
        return { error: "Could not reach the assistant. Check the backend and try again." };
    }
}
