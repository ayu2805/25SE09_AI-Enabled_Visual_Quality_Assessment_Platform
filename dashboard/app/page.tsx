"use client";

import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Activity, Clock, FileVideo, ListTree, PlayCircle, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { cn } from "@/lib/utils";

export default function Dashboard() {
  const [stats, setStats] = useState({ flows: 0, reports: 0, screenshots: 0 });
  const [recentReports, setRecentReports] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const [fRes, rRes, sRes] = await Promise.all([
          api.get("/flows").catch(() => ({ data: [] })),
          api.get("/reports").catch(() => ({ data: [] })),
          api.get("/available-data").catch(() => ({ data: [] }))
        ]);
        
        setStats({
          flows: fRes.data?.length || 0,
          reports: rRes.data?.length || 0,
          screenshots: sRes.data?.length || 0,
        });

        setRecentReports((rRes.data || []).slice(0, 5));
      } catch (e) {
        console.error("Error fetching stats", e);
      } finally {
        setIsLoading(false);
      }
    }
    fetchData();
  }, []);

  const cards = [
    { title: "Total Flows", value: stats.flows, icon: ListTree, color: "text-blue-500", bg: "bg-blue-500/10", border: "border-blue-500/20", href: "/flows" },
    { title: "Comparison Reports", value: stats.reports, icon: FileVideo, color: "text-purple-500", bg: "bg-purple-500/10", border: "border-purple-500/20", href: "/reports" },
    { title: "Screenshots App Versions", value: stats.screenshots, icon: Activity, color: "text-emerald-500", bg: "bg-emerald-500/10", border: "border-emerald-500/20", href: "/screenshots" },
  ];

  return (
    <div className="flex flex-col gap-8 w-full max-w-7xl">
      <div className="flex flex-col gap-2">
        <h2 className="text-3xl font-bold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-neutral-100 to-neutral-400 font-display">
          Welcome back
        </h2>
        <p className="text-neutral-400">Here's what's happening with your test automation today.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {cards.map((card, i) => (
          <Link key={i} href={card.href} className={cn("p-6 rounded-3xl border bg-neutral-900/40 backdrop-blur-sm flex flex-col gap-6 relative overflow-hidden group transition-all hover:bg-neutral-900/60 cursor-pointer hover:border-neutral-500/30", card.border)}>
            <div className={cn("absolute right-0 top-0 w-32 h-32 blur-[64px] rounded-full translate-x-1/2 -translate-y-1/2 transition-opacity opacity-20 group-hover:opacity-40", card.bg)} />
            <div className="flex justify-between items-start">
              <div className="flex flex-col gap-1">
                <p className="text-sm font-medium text-neutral-400">{card.title}</p>
                <div className="text-4xl font-semibold text-neutral-100 mt-1">
                  {isLoading ? <div className="h-10 w-16 bg-neutral-800 rounded animate-pulse" /> : card.value}
                </div>
              </div>
              <div className={cn("p-3 rounded-2xl", card.bg)}>
                <card.icon className={cn("h-6 w-6", card.color)} />
              </div>
            </div>
            
            <div className="flex items-center gap-2 text-xs text-neutral-500">
              <Clock className="w-3.5 h-3.5" />
              <span>Updated just now</span>
            </div>
          </Link>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mt-4">
        <div className="flex flex-col gap-6 p-6 rounded-3xl border border-neutral-800 bg-neutral-900/30">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-medium text-neutral-200">Recent Reports</h3>
            <Link href="/reports" className="text-sm text-indigo-400 hover:text-indigo-300 transition-colors">View all</Link>
          </div>
          
          <div className="flex flex-col gap-3">
            {isLoading ? (
              Array(3).fill(0).map((_, i) => <div key={i} className="h-16 bg-neutral-800/50 rounded-2xl animate-pulse" />)
            ) : recentReports.length > 0 ? (
              recentReports.map(report => (
                <Link key={report.id} href={`/reports/${report.id}`} className="flex items-center justify-between p-4 rounded-2xl border border-neutral-800 bg-neutral-900/50 hover:border-neutral-700 hover:bg-neutral-800/50 transition-colors group cursor-pointer">
                  <div className="flex items-center gap-4">
                    <div className="p-2 rounded-xl bg-purple-500/10 text-purple-400 group-hover:scale-110 transition-transform">
                      <ShieldCheck className="h-5 w-5" />
                    </div>
                    <div>
                      <h4 className="font-medium text-neutral-200">{report.package}</h4>
                      <p className="text-xs text-neutral-500 mt-0.5">{report.v1} vs {report.v2}</p>
                    </div>
                  </div>
                  <span className="text-xs text-neutral-500">{new Date(report.date).toLocaleDateString()}</span>
                </Link>
              ))
            ) : (
              <div className="py-12 flex flex-col items-center justify-center gap-3 text-neutral-500">
                <FileVideo className="h-10 w-10 opacity-50" />
                <p>No recent reports found.</p>
              </div>
            )}
          </div>
        </div>
        
        <div className="flex flex-col gap-6 p-6 rounded-3xl border border-neutral-800 bg-neutral-900/30">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-medium text-neutral-200">Quick Actions</h3>
          </div>
          
          <div className="grid grid-cols-2 gap-4 h-full">
            <Link href="/flows" className="flex flex-col items-center justify-center gap-3 p-6 rounded-2xl border border-neutral-800 bg-gradient-to-br from-neutral-800/40 to-neutral-900/60 hover:from-neutral-800/60 hover:to-neutral-800 hover:border-indigo-500/30 transition-all text-center group">
              <div className="p-3 bg-neutral-800 rounded-full group-hover:bg-indigo-500/20 group-hover:text-indigo-400 transition-colors">
                <ListTree className="h-6 w-6" />
              </div>
              <div>
                <span className="block font-medium text-neutral-200 mb-1">Create Flow</span>
                <span className="text-xs text-neutral-500">Write a new Maestro test</span>
              </div>
            </Link>
            
            <Link href="/compare" className="flex flex-col items-center justify-center gap-3 p-6 rounded-2xl border border-neutral-800 bg-gradient-to-br from-neutral-800/40 to-neutral-900/60 hover:from-neutral-800/60 hover:to-neutral-800 hover:border-purple-500/30 transition-all text-center group">
              <div className="p-3 bg-neutral-800 rounded-full group-hover:bg-purple-500/20 group-hover:text-purple-400 transition-colors">
                <PlayCircle className="h-6 w-6" />
              </div>
              <div>
                <span className="block font-medium text-neutral-200 mb-1">Run Comparison</span>
                <span className="text-xs text-neutral-500">Compare VQA across versions</span>
              </div>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
