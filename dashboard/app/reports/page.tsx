"use client";

import { useEffect, useState } from "react";
import api from "@/lib/api";
import Link from "next/link";
import { FileSearch, ShieldAlert, Trash2, Calendar, Folder } from "lucide-react";
import { cn } from "@/lib/utils";

interface Report {
  id: number;
  package: string;
  v1: string;
  v2: string;
  date: string;
}

export default function ReportsList() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchReports = async () => {
    try {
      const { data } = await api.get("/reports");
      setReports(data);
    } catch (e: any) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, []);

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this report forever?")) return;
    try {
      await api.delete(`/reports/${id}`);
      fetchReports();
    } catch (e: any) {
      alert("Error: " + (e.response?.data?.detail || e.message));
    }
  };

  if (loading) return <div className="text-neutral-500 animate-pulse">Loading reports...</div>;

  return (
    <div className="flex flex-col gap-8 max-w-6xl w-full">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold font-display tracking-tight text-neutral-100">Analysis Reports</h2>
          <p className="text-sm text-neutral-400 mt-1">Review AI-driven UI comparison results.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {reports.map(report => (
          <Link href={`/reports/${report.id}`} key={report.id} className="group bg-neutral-900/30 border border-neutral-800 hover:border-indigo-500/30 rounded-2xl p-6 flex flex-col gap-6 transition-all hover:bg-neutral-900/50 hover:shadow-xl hover:shadow-indigo-500/5 cursor-pointer relative overflow-hidden">
            <div className="absolute top-0 right-0 w-32 h-32 bg-purple-500/5 rounded-full blur-[40px] translate-x-1/2 -translate-y-1/2 opacity-0 group-hover:opacity-100 transition-opacity" />
            
            <div className="flex justify-between items-start z-10">
              <div className="p-3 bg-neutral-800 group-hover:bg-purple-500/20 rounded-2xl transition-colors text-neutral-400 group-hover:text-purple-400">
                <ShieldAlert className="w-6 h-6" />
              </div>
              <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                <button onClick={(e) => { e.preventDefault(); e.stopPropagation(); handleDelete(report.id); }} className="p-2 hover:bg-red-500/20 text-neutral-400 hover:text-red-400 rounded-lg transition-colors border border-transparent hover:border-red-500/30">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
            
            <div className="flex flex-col gap-1 z-10">
              <div className="flex items-center gap-2 text-xs font-medium text-indigo-400 mb-1">
                <Folder className="w-3.5 h-3.5" />
                {report.package}
              </div>
              <h3 className="font-semibold text-neutral-200 text-lg">v{report.v1} vs v{report.v2}</h3>
            </div>

            <div className="flex items-center justify-between z-10 border-t border-neutral-800 pt-5 text-sm text-neutral-500">
              <div className="flex items-center gap-2">
                <Calendar className="w-4 h-4 text-neutral-600" />
                {new Date(report.date).toLocaleDateString()}
              </div>
            </div>
          </Link>
        ))}
        {reports.length === 0 && (
          <div className="col-span-full py-20 flex flex-col items-center justify-center border-2 border-dashed border-neutral-800 rounded-3xl text-neutral-500 max-w-2xl mx-auto">
            <div className="p-4 bg-neutral-900 rounded-full mb-4">
              <FileSearch className="w-10 h-10 opacity-50" />
            </div>
            <p className="mb-2 font-medium text-neutral-400 text-lg">No reports found.</p>
            <p className="text-sm mb-6 max-w-sm text-center">Run a comparison between two application versions to generate a visual assessment report.</p>
            <Link 
              href="/compare"
              className="bg-indigo-600 hover:bg-indigo-500 text-white px-6 py-2.5 rounded-xl font-medium text-sm transition-colors shadow-lg shadow-indigo-500/20"
            >
              Start Comparison
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
