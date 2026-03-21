"use client";

import { useState, useEffect } from "react";
import api from "@/lib/api";
import { GitCompare, History, ShieldAlert, ArrowRight } from "lucide-react";

export default function ComparePage() {
  const [availableData, setAvailableData] = useState<any[]>([]);
  const [packages, setPackages] = useState<string[]>([]);
  const [selectedPackage, setSelectedPackage] = useState("");
  const [v1, setV1] = useState("");
  const [v2, setV2] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get("/available-data").then(res => {
      setAvailableData(res.data);
      const pkgs = Array.from(new Set(res.data.map((d: any) => d.package))) as string[];
      setPackages(pkgs);
      if (pkgs.length > 0) setSelectedPackage(pkgs[0]);
    });
  }, []);

  const versions = availableData
    .filter(d => d.package === selectedPackage)
    .map(d => d.version);

  useEffect(() => {
    if (versions.length > 0) {
      setV1(prev => versions.includes(prev) ? prev : versions[0]);
      setV2(prev => versions.includes(prev) ? prev : (versions.length > 1 ? versions[1] : versions[0]));
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedPackage, availableData]);

  const handleCompare = async () => {
    if (!selectedPackage || !v1 || !v2) return alert("Select package and both versions");
    setLoading(true);
    try {
      await api.post("/compare", { package: selectedPackage, v1, v2 });
      alert("Comparison queued! Check Reports page.");
    } catch (e: any) {
      alert("Error: " + (e.response?.data?.detail || e.message));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col gap-8 max-w-4xl">
      <div>
        <h2 className="text-2xl font-bold font-display tracking-tight text-neutral-100">Run Comparison</h2>
        <p className="text-neutral-400 mt-1">Cross-check UI consistency between two versions.</p>
      </div>

      <div className="bg-neutral-900/40 border border-neutral-800 rounded-3xl p-8 flex flex-col gap-10">
        <div className="flex flex-col gap-3 max-w-sm">
          <label className="text-sm font-medium text-neutral-300">Target Application</label>
          <select 
            value={selectedPackage} 
            onChange={e => setSelectedPackage(e.target.value)}
            className="w-full bg-neutral-950 border border-neutral-800 rounded-xl px-4 py-3 text-neutral-200 focus:outline-none focus:border-indigo-500 appearance-none font-medium transition-colors"
          >
            {packages.map(p => <option key={p} value={p}>{p}</option>)}
            {packages.length === 0 && <option>No data available</option>}
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-6 items-center">
          <div className="flex flex-col gap-3 md:col-span-2">
            <label className="text-sm font-medium text-neutral-300 flex items-center gap-2">
              <History className="w-4 h-4 text-neutral-500" />
              Baseline Version
            </label>
            <select 
              value={v1} 
              onChange={e => setV1(e.target.value)}
              className="w-full bg-neutral-950 border border-neutral-800 rounded-xl px-4 py-3 text-neutral-200 focus:outline-none focus:border-indigo-500 appearance-none font-medium transition-colors"
            >
              {versions.map(v => <option key={v} value={v}>{v}</option>)}
              {versions.length === 0 && <option>No versions available</option>}
            </select>
          </div>

          <div className="md:col-span-1 flex justify-center mt-7">
            <div className="p-3 bg-neutral-800/50 rounded-full border border-neutral-700/50">
              <ArrowRight className="w-5 h-5 text-neutral-500" />
            </div>
          </div>

          <div className="flex flex-col gap-3 md:col-span-2">
            <label className="text-sm font-medium text-neutral-300 flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-indigo-400" />
              Target Version
            </label>
            <select 
              value={v2} 
              onChange={e => setV2(e.target.value)}
              className="w-full bg-neutral-950 border border-neutral-800 rounded-xl px-4 py-3 text-neutral-200 focus:outline-none focus:border-indigo-500 appearance-none font-medium transition-colors"
            >
              {versions.map(v => <option key={v} value={v}>{v}</option>)}
              {versions.length === 0 && <option>No versions available</option>}
            </select>
          </div>
        </div>

        <div className="pt-6">
          <button
            onClick={handleCompare}
            disabled={loading || !selectedPackage || !v1 || !v2}
            className="bg-indigo-600 hover:bg-indigo-500 text-white px-8 py-3.5 rounded-xl font-medium flex items-center gap-2 transition-all shadow-lg shadow-indigo-500/20 disabled:opacity-50 disabled:cursor-not-allowed hover:scale-[1.02] active:scale-95 w-full sm:w-auto justify-center"
          >
            <GitCompare className="w-5 h-5" />
            {loading ? "Initializing..." : "Run Analysis"}
          </button>
        </div>
      </div>
    </div>
  );
}
