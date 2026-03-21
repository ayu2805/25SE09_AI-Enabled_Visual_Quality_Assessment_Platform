"use client";

import { useState, useEffect } from "react";
import api from "@/lib/api";
import { Plus, Edit2, Trash2, Code, Terminal, Play, ListTree, Activity, Square } from "lucide-react";
import { cn } from "@/lib/utils";

interface Flow {
  id: number;
  name: string;
  content: string;
  date: string;
}

export default function FlowsManager() {
  const [flows, setFlows] = useState<Flow[]>([]);
  const [loading, setLoading] = useState(true);
  const [isEditing, setIsEditing] = useState<Flow | null>(null);
  const [isCreating, setIsCreating] = useState(false);
  
  const [formData, setFormData] = useState({ name: "", content: "appId: com.example.app\n---\n- launchApp" });
  
  // Monitor States
  const [status, setStatus] = useState<"idle" | "running">("idle");
  const [runningFlowId, setRunningFlowId] = useState<number | null>(null);
  const [monitorLoading, setMonitorLoading] = useState(false);
  
  const fetchFlows = async () => {
    try {
      const { data } = await api.get("/flows");
      setFlows(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFlows();
  }, []);

  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (status === "running") {
      interval = setInterval(async () => {
        try {
          const res = await api.get("/monitor/status");
          if (!res.data.active) {
            setStatus("idle");
            setRunningFlowId(null);
          }
        } catch (e) {
          console.error("Failed to fetch monitor status", e);
        }
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [status]);

  const handleSave = async () => {
    try {
      if (isEditing) {
        await api.put(`/flows/${isEditing.id}`, formData);
      } else {
        await api.post("/flows", formData);
      }
      setIsEditing(null);
      setIsCreating(false);
      fetchFlows();
    } catch (e: any) {
      alert("Error saving flow: " + (e.response?.data?.detail || e.message));
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this flow?")) return;
    try {
      await api.delete(`/flows/${id}`);
      fetchFlows();
    } catch (e) {
      console.error(e);
    }
  };

  const handleStartMonitor = async (flowId: number) => {
    setMonitorLoading(true);
    try {
      await api.post("/monitor/start", { flow_id: flowId });
      setStatus("running");
      setRunningFlowId(flowId);
    } catch (e: any) {
      alert("Error starting monitoring: " + (e.response?.data?.detail || e.message));
    } finally {
      setMonitorLoading(false);
    }
  };

  const handleStopMonitor = async () => {
    setMonitorLoading(true);
    try {
      await api.post("/monitor/stop");
      setStatus("idle");
      setRunningFlowId(null);
    } catch (e: any) {
      alert("Error stopping monitoring: " + (e.response?.data?.detail || e.message));
      // In case backend gets out of sync, we let user try to stop anyway
      setStatus("idle");
      setRunningFlowId(null);
    } finally {
      setMonitorLoading(false);
    }
  };

  if (loading) return <div className="text-neutral-500 animate-pulse">Loading flows...</div>;

  return (
    <div className="flex flex-col gap-8 max-w-6xl w-full">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold font-display tracking-tight text-neutral-100 flex items-center gap-3">
            Automation & Monitoring
          </h2>
          <p className="text-sm text-neutral-400 mt-1">Manage Maestro scripts and live test execution.</p>
        </div>
        {!isCreating && !isEditing && (
          <button 
            onClick={() => { setFormData({ name: "", content: "appId: com.example.app\n---\n- launchApp" }); setIsCreating(true); }}
            className="bg-indigo-600 hover:bg-indigo-500 text-white px-5 py-2.5 rounded-xl text-sm font-medium transition-colors flex items-center gap-2 shadow-lg shadow-indigo-500/20"
          >
            <Plus className="w-4 h-4" />
            New Flow Script
          </button>
        )}
      </div>

      {status === "running" && (
        <div className="bg-emerald-500/10 border border-emerald-500/20 rounded-3xl p-6 flex flex-col sm:flex-row gap-6 justify-between items-center relative overflow-hidden animate-in fade-in zoom-in-95 duration-300">
          <div className="absolute right-0 top-0 p-32 bg-emerald-500/10 rounded-full blur-[100px] pointer-events-none" />
          <div className="flex items-center gap-4 z-10">
            <div className="p-3 bg-emerald-500/20 text-emerald-400 rounded-2xl animate-pulse">
              <Activity className="w-6 h-6" />
            </div>
            <div className="flex flex-col gap-1">
              <h3 className="text-lg font-bold text-emerald-400 leading-none">Active Session Running</h3>
              <p className="text-sm text-emerald-500/80">Capturing sequential screenshots via connected device...</p>
            </div>
          </div>
          <button
            onClick={handleStopMonitor}
            disabled={monitorLoading}
            className="bg-red-500/10 hover:bg-red-500/20 text-red-500 border border-red-500/30 px-6 py-3 rounded-xl font-medium flex items-center gap-2 transition-all disabled:opacity-50 disabled:cursor-not-allowed hover:scale-[1.02] active:scale-95 z-10 w-full sm:w-auto justify-center"
          >
            <Square className="w-4 h-4 fill-current" />
            {monitorLoading ? "Stopping..." : "Stop Session"}
          </button>
        </div>
      )}

      {(isCreating || isEditing) ? (
        <div className="bg-neutral-900/50 border border-neutral-800 rounded-3xl p-8 flex flex-col gap-6 animate-in fade-in slide-in-from-bottom-4 shadow-xl">
          <div className="flex justify-between items-center border-b border-neutral-800 pb-5">
            <h3 className="text-xl font-medium text-neutral-100 flex items-center gap-3">
              {isEditing ? <Edit2 className="w-5 h-5 text-indigo-400"/> : <Plus className="w-5 h-5 text-indigo-400"/>}
              {isEditing ? "Edit Flow Configuration" : "Create New Flow"}
            </h3>
            <div className="flex gap-3">
              <button 
                onClick={() => { setIsEditing(null); setIsCreating(false); }}
                className="text-sm px-5 py-2.5 rounded-xl text-neutral-400 hover:bg-neutral-800 transition-colors font-medium"
              >
                Cancel
              </button>
              <button 
                onClick={handleSave}
                className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm px-5 py-2.5 rounded-xl transition-colors font-medium shadow-lg shadow-indigo-500/20"
              >
                Save Script
              </button>
            </div>
          </div>
          
          <div className="flex flex-col gap-2">
            <label className="text-sm font-medium text-neutral-300">Flow Name</label>
            <input 
              value={formData.name}
              onChange={e => setFormData({ ...formData, name: e.target.value })}
              placeholder="e.g. Navigation Test Flow"
              className="bg-neutral-950 border border-neutral-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-indigo-500 transition-colors text-neutral-200"
            />
          </div>
          
          <div className="flex flex-col gap-2 flex-1">
            <label className="text-sm font-medium text-neutral-300 flex items-center gap-2">
              <Code className="w-4 h-4 text-indigo-400" />
              YAML Instructions
            </label>
            <textarea 
              value={formData.content}
              onChange={e => setFormData({ ...formData, content: e.target.value })}
              className="bg-neutral-950/80 border border-neutral-800 rounded-xl px-4 py-4 text-sm font-mono text-neutral-300 focus:outline-none focus:border-indigo-500 transition-colors min-h-[300px] leading-relaxed resize-y"
              spellCheck={false}
            />
            <p className="text-xs text-neutral-500 mt-2">
              Must start with an appId declaration: <code className="text-indigo-400 px-1.5 py-0.5 bg-indigo-500/10 rounded">appId: com.your.app</code>
            </p>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {flows.map(flow => {
            const isThisRunning = status === "running" && runningFlowId === flow.id;
            const isOtherRunning = status === "running" && runningFlowId !== flow.id;
            
            return (
              <div key={flow.id} className={cn(
                "group bg-neutral-900/40 border rounded-3xl p-6 flex flex-col gap-5 transition-all overflow-hidden relative",
                isThisRunning ? "border-emerald-500/50 shadow-lg shadow-emerald-500/5 bg-neutral-900/60" : "border-neutral-800 hover:border-indigo-500/30 hover:bg-neutral-900/60 hover:shadow-xl hover:shadow-indigo-500/5",
                isOtherRunning && "opacity-50 grayscale pointer-events-none"
              )}>
                
                {isThisRunning && <div className="absolute top-0 right-0 w-32 h-32 bg-emerald-500/10 rounded-full blur-[40px] translate-x-1/3 -translate-y-1/3" />}
                {!isThisRunning && <div className="absolute top-0 right-0 w-32 h-32 bg-indigo-500/5 rounded-full blur-[40px] translate-x-1/3 -translate-y-1/3 opacity-0 group-hover:opacity-100 transition-opacity" />}
                
                <div className="flex justify-between items-start z-10">
                  <div className={cn(
                    "p-3 rounded-2xl transition-colors",
                    isThisRunning ? "bg-emerald-500/20 text-emerald-400" : "bg-neutral-800 group-hover:bg-indigo-500/20 text-neutral-400 group-hover:text-indigo-400"
                  )}>
                    {isThisRunning ? <Activity className="w-5 h-5 animate-pulse" /> : <Terminal className="w-5 h-5" />}
                  </div>
                  
                  {!isThisRunning && (
                    <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity translate-x-2 group-hover:translate-x-0">
                      <button onClick={() => { setFormData({ name: flow.name, content: flow.content }); setIsEditing(flow); }} className="p-2 hover:bg-neutral-800 text-neutral-400 hover:text-indigo-400 rounded-lg transition-colors">
                        <Edit2 className="w-4 h-4" />
                      </button>
                      <button onClick={() => handleDelete(flow.id)} className="p-2 hover:bg-neutral-800 text-neutral-400 hover:text-red-400 rounded-lg transition-colors">
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  )}
                </div>
                
                <div className="flex flex-col flex-1 z-10">
                  <h3 className="text-lg font-semibold text-neutral-100 truncate">{flow.name}</h3>
                  <p className="text-xs text-neutral-500 mt-1">Updated {new Date(flow.date).toLocaleDateString()}</p>
                  <div className="mt-4 bg-neutral-950 border border-neutral-800/50 rounded-xl p-3 overflow-hidden text-xs font-mono text-neutral-500 max-h-[72px] opacity-70 relative">
                    <div className="absolute inset-x-0 bottom-0 h-8 bg-gradient-to-t from-neutral-950 to-transparent" />
                    {flow.content}
                  </div>
                </div>
                
                <div className="pt-4 mt-auto z-10 border-t border-neutral-800/60">
                  {isThisRunning ? (
                    <button
                      onClick={handleStopMonitor}
                      disabled={monitorLoading}
                      className="w-full flex items-center justify-center gap-2 py-2.5 rounded-xl text-sm font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 hover:bg-emerald-500/30 transition-colors"
                    >
                      <Square className="w-4 h-4 fill-current" />
                      {monitorLoading ? "Stopping..." : "Stop Running..."}
                    </button>
                  ) : (
                    <button
                      onClick={() => handleStartMonitor(flow.id)}
                      disabled={monitorLoading || isOtherRunning}
                      className="w-full flex items-center justify-center gap-2 py-2.5 rounded-xl text-sm font-medium bg-neutral-800/50 text-neutral-300 border border-transparent hover:border-indigo-500/30 hover:bg-indigo-500/10 hover:text-indigo-400 transition-colors group/btn"
                    >
                      <Play className="w-4 h-4 fill-current opacity-70 group-hover/btn:opacity-100" />
                      {monitorLoading ? "Starting..." : "Run Sequence"}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
          
          {flows.length === 0 && (
            <div className="col-span-full py-20 flex flex-col items-center justify-center border-2 border-dashed border-neutral-800 rounded-3xl text-neutral-500 bg-neutral-900/20">
              <div className="p-4 bg-neutral-900 rounded-full mb-4">
                <ListTree className="w-10 h-10 opacity-50" />
              </div>
              <p className="mb-2 font-medium text-lg text-neutral-300">No automation scripts found</p>
              <p className="text-sm text-neutral-500 max-w-sm text-center mb-6">Create your first Maestro flow to begin capturing automated screenshots of your application.</p>
              <button 
                onClick={() => { setFormData({ name: "", content: "appId: com.example.app\n---\n- launchApp" }); setIsCreating(true); }}
                className="bg-indigo-600 hover:bg-indigo-500 text-white px-6 py-2.5 rounded-xl font-medium text-sm transition-colors shadow-lg shadow-indigo-500/20"
              >
                Create Script
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
