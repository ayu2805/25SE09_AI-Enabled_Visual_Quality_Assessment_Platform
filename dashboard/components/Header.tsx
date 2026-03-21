"use client";

import { usePathname } from "next/navigation";

export function Header() {
  const pathname = usePathname();

  const getPageTitle = () => {
    if (pathname === "/") return "Overview";
    if (pathname.startsWith("/flows")) return "Automation & Monitoring";
    if (pathname.startsWith("/compare")) return "Run Comparison";
    if (pathname.startsWith("/reports")) return "Comparison Reports";
    if (pathname.startsWith("/screenshots")) return "Screenshot Gallery";
    return "Dashboard";
  };

  return (
    <header className="h-20 border-b border-neutral-800 bg-neutral-900/40 backdrop-blur-xl flex items-center justify-between px-8 sticky top-0 z-10 w-full">
      <h1 className="text-2xl font-semibold tracking-tight text-neutral-100">
        {getPageTitle()}
      </h1>
    </header>
  );
}
