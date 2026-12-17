"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const navigation = [
    { label: "Overview", href: "/" },
    { label: "Inventory", href: "/inventory" },
    { label: "Orders", href: "/orders" },
    { label: "Webhook Events", href: "/integrations" },
    { label: "AI Assistant", href: "/assistant" },
    { label: "Synchronization", href: "/synchronization" },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="bg-slate-950 text-slate-300 lg:sticky lg:top-0 lg:h-screen lg:w-64 lg:shrink-0">

      <div className="border-b border-slate-800 px-6 py-6">
        <Link href="/" className="block">
          <span className="text-xl font-bold tracking-tight text-white">
            NovaCommerce
          </span>

          <p className="mt-1 text-xs text-slate-400">
            Operations Platform
          </p>
        </Link>
      </div>

      <div className="p-4">

        <p className="mb-4 px-3 text-xs font-semibold tracking-widest text-slate-500">
          WORKSPACE
        </p>

        <nav
          aria-label="Main navigation"
          className="flex flex-wrap gap-2 lg:flex-col"
        >
          {navigation.map((item) => {
            const isActive =
              item.href === "/"
                ? pathname === "/"
                : pathname === item.href ||
                  pathname.startsWith(`${item.href}/`);

            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={isActive ? "page" : undefined}
                className={`rounded-lg px-4 py-3 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-indigo-600 text-white"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="mt-8 hidden border-t border-slate-800 pt-6 lg:block">

          <p className="mb-3 px-3 text-xs font-semibold tracking-widest text-slate-500">
            COMING NEXT
          </p>

          <p className="px-4 py-3 text-sm text-slate-500">
            Shipping
          </p>

        </div>
      </div>

    </aside>
  );
}