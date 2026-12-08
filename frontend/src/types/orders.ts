export type DashboardOrderItem = {
    line_number: number;
    product_id: number;
    product_name: string;
    quantity: number;
};

export type DashboardOrder = {
    order_id: number;
    external_order_id: number;
    source: string;
    status: string;
    total: string | null;
    currency: string | null;
    created_at: string;
    items: DashboardOrderItem[];
};

export type OrdersPage = {
    items: DashboardOrder[];
    has_next: boolean;
};

export type OrdersQuery = {
    source: "" | "local" | "woocommerce";
    status: string;
    page: number;
};