"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, ListTree, PlaySquare, FileVideo, Library, Activity } from "lucide-react";
import { cn } from "@/lib/utils";

const routes = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/flows", label: "Automations", icon: ListTree },
  { href: "/compare", label: "Comparisons", icon: PlaySquare },
  { href: "/reports", label: "Reports", icon: FileVideo },
  { href: "/screenshots", label: "Screenshots", icon: Library },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <div className="w-64 border-r border-neutral-800 bg-neutral-900/50 min-h-screen flex flex-col p-4">
      <div className="flex items-center gap-3 px-2 py-4 mb-6">
        <div className="p-1.5 bg-indigo-500/20 rounded-lg">
          <Activity className="h-6 w-6 text-indigo-400" />
        </div>
        <span className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-indigo-400 to-purple-400 tracking-tight">
          25SE09
        </span>
      </div>
      <nav className="flex-1 flex flex-col gap-1.5">
        {routes.map((route) => {
          const isActive = pathname === route.href || (route.href !== "/" && pathname.startsWith(route.href));
          return (
            <Link
              key={route.href}
              href={route.href}
              className={cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200",
                isActive
                  ? "bg-indigo-500/10 text-indigo-400"
                  : "text-neutral-400 hover:bg-neutral-800/80 hover:text-neutral-200"
              )}
            >
              <route.icon className={cn("h-5 w-5", isActive ? "text-indigo-400" : "text-neutral-500")} />
              {route.label}
            </Link>
          );
        })}
      </nav>
      
    </div>
  );
}
