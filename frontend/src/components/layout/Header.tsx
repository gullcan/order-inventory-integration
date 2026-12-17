"use client";

import { usePathname } from "next/navigation";

const pageTitles: Record<string, string> = {
  "/": "Overview",
  "/inventory": "Inventory",
  "/orders": "Orders",
  "/orders/valuation": "Order valuation",
  "/integrations": "Webhook Events",
  "/assistant": "AI Operations Assistant",
  "/synchronization": "Synchronization",
};

export default function Header() {
  const pathname = usePathname();

  const title = pageTitles[pathname] ?? "Workspace";

  return (
    <header className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4">

      <div className="text-sm text-slate-500">
        Workspace
        <span className="mx-2 text-slate-300">/</span>
        <span className="font-medium text-slate-900">
          {title}
        </span>
      </div>

      <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">
        {process.env.NODE_ENV === "production" ? "Operations" : "Development"}
      </span>

    </header>
  );
}
