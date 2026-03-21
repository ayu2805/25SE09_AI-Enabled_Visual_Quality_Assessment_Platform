"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import api from "@/lib/api";
import { ArrowLeft, Maximize2, ShieldCheck, HelpCircle, XCircle, ChevronDown, ChevronUp, ChevronLeft, ChevronRight } from "lucide-react";
import Image from "next/image";

function parseReportToLabels(text: string) {
  if (!text) return [];
  const generatedLabels = [];
  const screens = text.split(/Screen (\d+):/g);
  
  if (screens.length === 1) {
    const lines = text.split('\n');
    let changeNum = 1;
    let foundAny = false;
    for (const line of lines) {
      const match = line.match(/^\s*(?:\d+[\.\)]|\*|-)\s+(.*)$/);
      if (match) {
        foundAny = true;
        generatedLabels.push({ screen_number: 1, change_number: changeNum++, change_text: match[1].trim(), label: "Needs Review" });
      }
    }
    if (!foundAny && text.trim().length > 0) {
       generatedLabels.push({ screen_number: 1, change_number: 1, change_text: text.trim().substring(0, 300), label: "Needs Review" });
    }
    return generatedLabels;
  }

  for (let i = 1; i < screens.length; i += 2) {
    const screenNum = parseInt(screens[i], 10);
    const content = (screens[i + 1] || "");
    
    const lines = content.split('\n');
    let changeNum = 1;
    let foundAny = false;
    for (const line of lines) {
      const match = line.match(/^\s*(?:\d+[\.\)]|\*|-)\s+(.*)$/);
      if (match) {
        foundAny = true;
        generatedLabels.push({ screen_number: screenNum, change_number: changeNum++, change_text: match[1].trim(), label: "Needs Review" });
      }
    }
    if (!foundAny && content.trim()) {
       generatedLabels.push({ screen_number: screenNum, change_number: 1, change_text: content.trim().substring(0, 300), label: "Needs Review" });
    }
  }
  return generatedLabels;
}

export default function ReportDetail() {
  const { report_id } = useParams();
  const router = useRouter();
  
  const [report, setReport] = useState<any>(null);
  const [labels, setLabels] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isReportExpanded, setIsReportExpanded] = useState(false);
  const [currentArtifactIndex, setCurrentArtifactIndex] = useState(0);

  const fetchReport = async () => {
    try {
      const [rRes, lRes] = await Promise.all([
        api.get(`/reports/${report_id}`),
        api.get(`/reports/${report_id}/labels`)
      ]);
      setReport(rRes.data);
      
      let initialLabels = lRes.data;
      if (initialLabels.length === 0 && rRes.data.report) {
         initialLabels = parseReportToLabels(rRes.data.report);
      }
      setLabels(initialLabels);
    } catch (e) {
      console.error(e);
      alert("Error loading report");
      router.push("/reports");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (report_id) fetchReport();
  }, [report_id]);

  const updateLabel = async (screenNumber: number, changeNumber: number, changeText: string, label: string) => {
    try {
      await api.put(`/reports/${report_id}/labels`, {
        labels: [{ screen_number: screenNumber, change_number: changeNumber, change_text: changeText, label }]
      });
      fetchReport();
    } catch (e: any) {
      alert("Error saving: " + e.message);
    }
  };

  const getLabelIcon = (label: string) => {
    switch(label) {
      case "Accept": return <ShieldCheck className="w-5 h-5 text-emerald-400" />;
      case "Bug": return <XCircle className="w-5 h-5 text-red-400" />;
      case "Needs Review": return <HelpCircle className="w-5 h-5 text-orange-400" />;
      default: return null;
    }
  };

  if (loading) return <div className="text-neutral-500 animate-pulse text-lg">Loading analysis context...</div>;
  if (!report) return <div>Report not found</div>;

  return (
    <div className="flex flex-col gap-8 max-w-6xl w-full">
      <div className="flex justify-between items-center border-b border-neutral-800 pb-6">
        <div className="flex items-center gap-4">
          <button 
            onClick={() => router.back()} 
            className="p-3 bg-neutral-900 hover:bg-neutral-800 rounded-2xl border border-neutral-800 transition-colors text-neutral-400 hover:text-indigo-400"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h2 className="text-2xl font-bold font-display tracking-tight text-neutral-100 flex items-center gap-3">
              Assessment Results
              <span className="text-xs font-medium px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-400 tracking-wide uppercase border border-indigo-500/20">
                ID #{report_id}
              </span>
            </h2>
            <p className="text-sm text-neutral-400 mt-1">Detailed visual diffs and detected anomalies.</p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-8">
        <div className="flex flex-col gap-6 w-full overflow-hidden xl:order-1">
          <h3 className="text-lg font-medium text-neutral-200 border-b border-neutral-800 pb-2">Generated Artifacts</h3>
          <div className="bg-neutral-900/40 border border-neutral-800 rounded-3xl flex flex-col items-center justify-center p-6 relative h-[600px] overflow-hidden group">
            {report.artifacts && report.artifacts.length > 0 ? (
               <div className="relative w-full h-full flex items-center overflow-hidden rounded-2xl">
                  <div 
                    className={`flex h-full w-full transition-transform duration-500 ease-in-out ${
                      [
                        "translate-x-0",
                        "-translate-x-[100%]",
                        "-translate-x-[200%]",
                        "-translate-x-[300%]",
                        "-translate-x-[400%]",
                        "-translate-x-[500%]",
                        "-translate-x-[600%]",
                        "-translate-x-[700%]",
                        "-translate-x-[800%]",
                        "-translate-x-[900%]"
                      ][currentArtifactIndex] || "translate-x-0"
                    }`}
                  >
                    {report.artifacts.map((art: any) => (
                      <div key={art.id} className="min-w-full h-full flex-shrink-0 flex items-center justify-center">
                        <img 
                          src={`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}${art.url}`} 
                          alt={art.name}
                          className="object-contain w-full h-full bg-neutral-900/40"
                          onError={e => e.currentTarget.classList.add('hidden')}
                        />
                      </div>
                    ))}
                  </div>

                  {report.artifacts.length > 1 && (
                    <>
                      <button 
                         onClick={() => setCurrentArtifactIndex(prev => prev === 0 ? report.artifacts.length - 1 : prev - 1)}
                         className="absolute left-2 p-3 bg-neutral-900/80 hover:bg-indigo-500/20 text-white rounded-full border border-neutral-700 opacity-0 group-hover:opacity-100 transition-all hover:border-indigo-500/50 hover:text-indigo-400 focus:opacity-100"
                      >
                        <ChevronLeft className="w-5 h-5" />
                      </button>
                      <button 
                         onClick={() => setCurrentArtifactIndex(prev => prev === report.artifacts.length - 1 ? 0 : prev + 1)}
                         className="absolute right-2 p-3 bg-neutral-900/80 hover:bg-indigo-500/20 text-white rounded-full border border-neutral-700 opacity-0 group-hover:opacity-100 transition-all hover:border-indigo-500/50 hover:text-indigo-400 focus:opacity-100"
                      >
                        <ChevronRight className="w-5 h-5" />
                      </button>
                      
                      <div className="absolute bottom-4 left-1/2 -translate-x-1/2 flex items-center gap-2 px-4 py-2 bg-neutral-900/90 rounded-xl border border-neutral-800 backdrop-blur-xl shadow-xl shadow-black/50">
                         <span className="text-xs font-semibold text-neutral-300 tracking-wide uppercase">
                           {currentArtifactIndex + 1} OF {report.artifacts.length}
                         </span>
                      </div>
                    </>
                  )}
               </div>
            ) : (
               <div className="flex flex-col items-center justify-center text-neutral-500">
                  <ShieldCheck className="w-12 h-12 mb-4 opacity-50" />
                  <p>No artifacts generated or retained.</p>
               </div>
            )}
          </div>
        </div>

        <div className="flex flex-col gap-6 xl:order-2">
          <h3 className="text-lg font-medium text-neutral-200 border-b border-neutral-800 pb-2">Label Validation</h3>
          <div className="bg-neutral-900/40 border border-neutral-800 rounded-3xl p-6 flex flex-col gap-4 h-[600px] overflow-y-auto relative">
            {labels.length > 0 ? labels.map((lbl, idx) => (
              <div key={idx} className="bg-neutral-950 border border-neutral-800 rounded-2xl p-5 flex flex-col gap-4">
                <div className="flex items-start justify-between">
                  <div className="flex flex-col gap-1 pr-4">
                    <span className="text-xs font-medium text-neutral-500 tracking-wider">
                      Screen {lbl.screen_number} • Change {lbl.change_number}
                    </span>
                    <p className="text-sm text-neutral-300 font-medium leading-relaxed">{lbl.change_text}</p>
                  </div>
                  <div className="flex items-center gap-2 min-w-[120px] justify-end">
                    {getLabelIcon(lbl.label || "None")}
                    <span className="text-xs font-semibold uppercase tracking-wider text-neutral-500">{lbl.label || "Unlabeled"}</span>
                  </div>
                </div>
                
                <div className="flex gap-2 pt-4 border-t border-neutral-800/60 w-full justify-between">
                  <button 
                    onClick={() => updateLabel(lbl.screen_number, lbl.change_number, lbl.change_text, "Accept")}
                    className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-xl text-sm font-medium transition-all ${lbl.label === "Accept" ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30" : "bg-neutral-800/50 hover:bg-emerald-500/10 hover:text-emerald-400 text-neutral-500"}`}
                  >
                    Accept
                  </button>
                  <button 
                    onClick={() => updateLabel(lbl.screen_number, lbl.change_number, lbl.change_text, "Bug")}
                    className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-xl text-sm font-medium transition-all ${lbl.label === "Bug" ? "bg-red-500/20 text-red-400 border border-red-500/30" : "bg-neutral-800/50 hover:bg-red-500/10 hover:text-red-400 text-neutral-500"}`}
                  >
                    Bug
                  </button>
                  <button 
                    onClick={() => updateLabel(lbl.screen_number, lbl.change_number, lbl.change_text, "Needs Review")}
                    className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-xl text-sm font-medium transition-all ${lbl.label === "Needs Review" ? "bg-orange-500/20 text-orange-400 border border-orange-500/30" : "bg-neutral-800/50 hover:bg-orange-500/10 hover:text-orange-400 text-neutral-500"}`}
                  >
                    Needs Review
                  </button>
                </div>
              </div>
            )) : <p className="text-neutral-500 text-center py-10 font-medium w-full flex-1 p-4 border border-dashed border-neutral-800 rounded-2xl">No labels generated for this report.</p>}
          </div>
        </div>
      </div>

      <div className="mt-8 flex flex-col gap-6">
        <div className="bg-neutral-900/40 border border-neutral-800 rounded-3xl overflow-hidden p-6 relative transition-all">
          <div className="flex justify-between items-center cursor-pointer select-none" onClick={() => setIsReportExpanded(!isReportExpanded)}>
            <div className="flex flex-col">
              <h3 className="text-lg font-medium text-neutral-200 flex items-center gap-2">
                AI Analysis
              </h3>
              {!isReportExpanded && <p className="text-sm text-neutral-500 mt-1">Written assessment of the visual changes detected by the model.</p>}
            </div>
            {isReportExpanded ? (
              <div className="p-2 bg-neutral-800 rounded-lg text-neutral-400"><ChevronUp className="w-5 h-5" /></div>
            ) : (
              <div className="p-2 hover:bg-neutral-800 rounded-lg text-neutral-400 transition-colors"><ChevronDown className="w-5 h-5" /></div>
            )}
          </div>
          {isReportExpanded && (
            <div className="prose prose-invert prose-indigo text-neutral-300 font-sans leading-relaxed text-sm bg-neutral-950/80 p-8 rounded-2xl border border-neutral-800 mt-6 shadow-inner w-full">
              <pre className="whitespace-pre-wrap font-sans">
                {report.report}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
