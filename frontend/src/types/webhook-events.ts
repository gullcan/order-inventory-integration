export type WebhookStatus = "pending" | "processed" | "failed";

export type DashboardWebhookEvent = {
    id: string;
    topic: string;
    resource_id: string;
    status: WebhookStatus;
    attempt_count: number;
    last_error: string | null;
    received_at: string;
    processed_at: string | null;
    next_attempt_at: string | null;
};

export type WebhookEventsPage = {
    items: DashboardWebhookEvent[];
    has_next: boolean;
};