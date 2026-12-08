export type InventoryProduct = {
    id: number;
    name: string;
    sku: string | null;
    stock_quantity: number;
    source: string;
    external_product_id: number | null;
};

export type InventoryPage = {
    items: InventoryProduct[];
    has_next: boolean;
};

export type InventoryQuery = {
    q: string;
    source: "" | "local" | "woocommerce";
    page: number;
};