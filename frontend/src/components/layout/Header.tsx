"use client";

import { usePathname } from "next/navigation";

const pageTitles: Record<string, string> = {
  "/": "Overview",
  "/inventory": "Inventory",
  "/orders": "Orders",
  "/integrations": "Webhook Events",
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
        Development
      </span>

    </header>
  );
}