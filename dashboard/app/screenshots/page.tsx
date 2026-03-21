"use client";

import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Folder, Image as ImageIcon, Trash2, Layers, Download } from "lucide-react";
import { cn } from "@/lib/utils";

export default function ScreenshotsPage() {
  const [screenshots, setScreenshots] = useState<any[]>([]);
  const [grouped, setGrouped] = useState<any>({});
  const [loading, setLoading] = useState(true);

  const fetchScreenshots = async () => {
    try {
      const { data } = await api.get("/screenshots");
      setScreenshots(data);
      
      const grp: any = {};
      data.forEach((s: any) => {
        if (!grp[s.package]) grp[s.package] = {};
        if (!grp[s.package][s.version]) grp[s.package][s.version] = [];
        grp[s.package][s.version].push(s);
      });
      setGrouped(grp);
    } catch (e: any) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchScreenshots();
  }, []);

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this screenshot?")) return;
    try {
      await api.delete(`/screenshots/${id}`);
      fetchScreenshots();
    } catch (e: any) {
      alert("Error: " + e.message);
    }
  };

  const handleBulkDelete = async (pkg: string, ver: string) => {
    if (!confirm(`Delete all screenshots for ${pkg} v${ver}?`)) return;
    try {
      await api.delete(`/screenshots?package=${encodeURIComponent(pkg)}&version=${encodeURIComponent(ver)}`);
      fetchScreenshots();
    } catch (e: any) {
      alert("Error: " + e.message);
    }
  };

  if (loading) return <div className="text-neutral-500 animate-pulse text-lg">Loading visual assets...</div>;

  return (
    <div className="flex flex-col gap-8 max-w-[1600px] w-full">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold font-display tracking-tight text-neutral-100 flex items-center gap-3">
            Screenshot Library
            <span className="text-xs font-medium px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">{screenshots.length} Images</span>
          </h2>
          <p className="text-sm text-neutral-400 mt-1">Manage and review raw visual data captured during test runs.</p>
        </div>
      </div>

      <div className="flex flex-col gap-10">
        {Object.keys(grouped).map(pkg => (
          <div key={pkg} className="flex flex-col gap-6">
            <h3 className="text-xl font-bold tracking-tight text-neutral-200 flex items-center gap-3 bg-neutral-900 border border-neutral-800 px-6 py-4 rounded-3xl w-max relative overflow-hidden group">
              <div className="absolute inset-0 bg-gradient-to-r from-indigo-500/10 to-purple-500/10 opacity-0 group-hover:opacity-100 transition-opacity" />
              <Layers className="w-5 h-5 text-indigo-400" />
              {pkg}
            </h3>
            
            <div className="grid grid-cols-1 gap-8">
              {Object.keys(grouped[pkg]).map(ver => (
                <div key={ver} className="bg-neutral-900/40 border border-neutral-800 rounded-3xl p-6 flex flex-col gap-6">
                  <div className="flex justify-between items-center border-b border-neutral-800 pb-4">
                    <div className="flex items-center gap-3">
                      <div className="p-2 bg-indigo-500/10 rounded-xl text-indigo-400">
                        <Folder className="w-5 h-5" />
                      </div>
                      <h4 className="text-lg font-medium text-neutral-300">Version: <span className="text-neutral-100 font-bold">{ver}</span></h4>
                      <span className="text-xs font-medium px-2 py-1 rounded-lg bg-neutral-800/80 text-neutral-500 border border-neutral-700/50">
                        {grouped[pkg][ver].length} items
                      </span>
                    </div>
                    <button 
                      onClick={() => handleBulkDelete(pkg, ver)}
                      className="flex items-center gap-2 px-4 py-2 bg-red-500/10 text-red-500 hover:bg-red-500/20 border border-red-500/20 rounded-xl transition-colors text-sm font-medium"
                    >
                      <Trash2 className="w-4 h-4" />
                      Clear Version
                    </button>
                  </div>
                  
                  <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-6">
                    {grouped[pkg][ver].map((s: any) => (
                      <div key={s.id} className="group relative bg-neutral-950 border border-neutral-800 hover:border-indigo-500/50 rounded-2xl overflow-hidden transition-all hover:shadow-xl hover:shadow-indigo-500/10 flex flex-col">
                        <div className="aspect-[9/16] relative w-full flex items-center justify-center p-2 bg-neutral-900/20">
                          <img 
                            src={`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/screenshots/${s.id}`} 
                            className="object-contain w-full h-full rounded-xl mix-blend-screen opacity-80 group-hover:opacity-100 group-hover:scale-105 transition-all duration-300"
                            alt={`Screenshot ${s.id}`}
                            onError={e => e.currentTarget.style.display = 'none'}
                          />
                        </div>
                        
                        <div className="p-4 flex flex-col gap-2 border-t border-neutral-800 bg-neutral-950/80 absolute w-full bottom-0 translate-y-full group-hover:translate-y-0 transition-transform duration-300">
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-mono text-neutral-500">ID: {s.id}</span>
                            <span className="text-xs font-medium text-indigo-400">{new Date(s.date).toLocaleDateString()}</span>
                          </div>
                          
                          <div className="flex gap-2">
                            <button 
                              onClick={() => handleDelete(s.id)}
                              className="flex-1 py-1.5 flex items-center justify-center gap-1.5 text-xs font-medium bg-red-500/10 text-red-500 hover:bg-red-500 hover:text-white rounded-lg transition-colors border border-red-500/30"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                              Delete
                            </button>
                            <a 
                              href={`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/screenshots/${s.id}`}
                              target="_blank"
                              download
                              className="flex-1 py-1.5 flex items-center justify-center gap-1.5 text-xs font-medium bg-indigo-500/10 text-indigo-400 hover:bg-indigo-500 hover:text-white rounded-lg transition-colors border border-indigo-500/30"
                            >
                              <Download className="w-3.5 h-3.5" />
                              Save
                            </a>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
        {screenshots.length === 0 && (
          <div className="col-span-full py-24 flex flex-col items-center justify-center border-2 border-dashed border-neutral-800 rounded-3xl text-neutral-500 max-w-2xl mx-auto w-full group hover:border-indigo-500/30 transition-colors">
            <div className="p-4 bg-neutral-900 rounded-full mb-6 group-hover:bg-indigo-500/10 transition-colors">
              <ImageIcon className="w-12 h-12 opacity-50 group-hover:text-indigo-400 transition-colors" />
            </div>
            <p className="mb-2 font-medium text-neutral-300 text-lg">Empty Library</p>
            <p className="text-sm max-w-sm text-center leading-relaxed">No screenshots have been captured yet. Start a monitoring session to begin testing UI components.</p>
          </div>
        )}
      </div>
    </div>
  );
}
