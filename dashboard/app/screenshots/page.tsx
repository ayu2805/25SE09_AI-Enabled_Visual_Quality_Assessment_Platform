"use client";

import { useEffect, useState, useRef } from "react";
import api from "@/lib/api";
import { Folder, Image as ImageIcon, Trash2, Layers, Download, Upload, X, Plus, Check, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

export default function ScreenshotsPage() {
  const [screenshots, setScreenshots] = useState<any[]>([]);
  const [grouped, setGrouped] = useState<any>({});
  const [loading, setLoading] = useState(true);
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadFiles, setUploadFiles] = useState<File[]>([]);
  const [selectedApp, setSelectedApp] = useState("");
  const [selectedVersion, setSelectedVersion] = useState("");
  const [newAppName, setNewAppName] = useState("");
  const [newVersionName, setNewVersionName] = useState("");
  const [isNewApp, setIsNewApp] = useState(false);
  const [isNewVersion, setIsNewVersion] = useState(false);
  const [previews, setPreviews] = useState<string[]>([]);
  const [viewImage, setViewImage] = useState<string | null>(null);
  const previewsRef = useRef<string[]>([]);

  useEffect(() => {
    previewsRef.current = previews;
  }, [previews]);

  useEffect(() => {
    return () => {
      previewsRef.current.forEach(url => URL.revokeObjectURL(url));
    };
  }, []);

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

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadFiles || uploadFiles.length === 0) return;

    const pkg = isNewApp ? newAppName : selectedApp;
    const ver = (isNewApp || isNewVersion) ? newVersionName : selectedVersion;

    if (!pkg || !ver) {
      alert("Please provide application and version names.");
      return;
    }

    setUploading(true);
    const formData = new FormData();
    formData.append("package", pkg);
    formData.append("version", ver);
    for (let i = 0; i < uploadFiles.length; i++) {
      formData.append("files", uploadFiles[i]);
    }

    try {
      await api.post("/screenshots", formData, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      setShowUploadModal(false);
      setSelectedApp("");
      setSelectedVersion("");
      setNewAppName("");
      setNewVersionName("");
      setIsNewApp(false);
      setIsNewVersion(false);
      setUploadFiles([]);
      setPreviews([]);
      fetchScreenshots();
    } catch (e: any) {
      alert("Upload failed: " + e.message);
    } finally {
      setUploading(false);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files) return;

    const newFiles = Array.from(files).filter(file => {
      return !uploadFiles.some(f => f.name === file.name && f.size === file.size);
    });

    if (newFiles.length === 0 && files.length > 0) {
      return;
    }

    setUploadFiles(prev => [...prev, ...newFiles]);
    const urls = newFiles.map(file => URL.createObjectURL(file));
    setPreviews(prev => [...prev, ...urls]);
  };

  const removeFile = (index: number) => {
    const url = previews[index];
    URL.revokeObjectURL(url);
    setUploadFiles(prev => prev.filter((_, i) => i !== index));
    setPreviews(prev => prev.filter((_, i) => i !== index));
  };

  const handleDownload = async (id: number, pkg: string, ver: string) => {
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/screenshots/${id}`);
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${pkg}_${ver}_${id}.png`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (error) {
      alert("Download failed. Please try again.");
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
        <button
          onClick={() => setShowUploadModal(true)}
          className="flex items-center gap-2 px-6 py-3 bg-indigo-600 hover:bg-indigo-500 text-white rounded-2xl transition-all shadow-lg shadow-indigo-500/20 font-medium"
        >
          <Upload className="w-5 h-5" />
          Upload Screenshots
        </button>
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
                        <div className="aspect-[9/16] relative w-full flex items-center justify-center p-2 bg-neutral-900/20 cursor-zoom-in" onClick={() => setViewImage(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/screenshots/${s.id}`)}>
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
                            <button
                              onClick={() => handleDownload(s.id, pkg, ver)}
                              className="flex-1 py-1.5 flex items-center justify-center gap-1.5 text-xs font-medium bg-indigo-500/10 text-indigo-400 hover:bg-indigo-500 hover:text-white rounded-lg transition-colors border border-indigo-500/30"
                            >
                              <Download className="w-3.5 h-3.5" />
                              Save
                            </button>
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

      {showUploadModal && (
        <div 
          onClick={() => setShowUploadModal(false)}
          className="fixed inset-0 z-50 flex items-start justify-center p-4 pt-24 pb-24 bg-black/60 backdrop-blur-sm overflow-y-auto animate-in fade-in duration-200"
        >
          <div 
            onClick={(e) => e.stopPropagation()}
            className="bg-neutral-900 border border-neutral-800 rounded-[2rem] w-full max-w-lg overflow-hidden shadow-2xl animate-in zoom-in-95 duration-200"
          >
            <div className="flex items-center justify-between p-6 border-b border-neutral-800 bg-neutral-900/50">
              <div className="flex items-center gap-4">
                <div className="p-3 bg-indigo-500/10 rounded-2xl text-indigo-400">
                  <Upload className="w-6 h-6" />
                </div>
                <div>
                  <h3 className="text-xl font-bold text-neutral-100">Upload Screenshots</h3>
                  <p className="text-sm text-neutral-400">Add new visual assets to your library</p>
                </div>
              </div>
              <button
                onClick={() => setShowUploadModal(false)}
                className="p-2 hover:bg-neutral-800 rounded-xl transition-colors text-neutral-500"
              >
                <X className="w-6 h-6" />
              </button>
            </div>

            <form onSubmit={handleUpload} className="p-6 flex flex-col gap-6">
              <div className="grid grid-cols-1 gap-6">
                <div className="flex flex-col gap-2">
                  <div className="flex items-center justify-between ml-1">
                    <label className="text-sm font-medium text-neutral-300">Application</label>
                    <button
                      type="button"
                      onClick={() => {
                        setIsNewApp(!isNewApp);
                        setSelectedApp("");
                        setIsNewVersion(false);
                      }}
                      className={cn(
                        "text-xs font-bold px-3 py-1 rounded-full transition-all flex items-center gap-1.5",
                        isNewApp
                          ? "bg-indigo-500 text-white"
                          : "bg-neutral-800 text-neutral-400 hover:bg-neutral-700 hover:text-neutral-200"
                      )}
                    >
                      {isNewApp ? <Check className="w-3 h-3" /> : <Plus className="w-3 h-3" />}
                      New Application
                    </button>
                  </div>

                  {isNewApp ? (
                    <input
                      type="text"
                      placeholder="e.g. com.example.app"
                      value={newAppName}
                      onChange={(e) => setNewAppName(e.target.value)}
                      className="w-full bg-neutral-950 border border-indigo-500/30 rounded-2xl px-4 py-3 text-neutral-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500/50 transition-all animate-in slide-in-from-top-1 duration-200"
                      required
                    />
                  ) : (
                    <select
                      value={selectedApp}
                      onChange={(e) => {
                        setSelectedApp(e.target.value);
                        setSelectedVersion("");
                        setIsNewVersion(false);
                      }}
                      className="w-full bg-neutral-950 border border-neutral-800 rounded-2xl px-4 py-3 text-neutral-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500/50 transition-all appearance-none cursor-pointer"
                      required
                    >
                      <option value="" disabled>Select an application</option>
                      {Object.keys(grouped).map(pkg => (
                        <option key={pkg} value={pkg}>{pkg}</option>
                      ))}
                    </select>
                  )}
                </div>

                {!isNewApp && selectedApp && (
                  <div className="flex flex-col gap-2 animate-in slide-in-from-top-2 duration-200">
                    <div className="flex items-center justify-between ml-1">
                      <label className="text-sm font-medium text-neutral-300">Version</label>
                      <button
                        type="button"
                        onClick={() => {
                          setIsNewVersion(!isNewVersion);
                          setSelectedVersion("");
                        }}
                        className={cn(
                          "text-xs font-bold px-3 py-1 rounded-full transition-all flex items-center gap-1.5",
                          isNewVersion
                            ? "bg-indigo-500 text-white"
                            : "bg-neutral-800 text-neutral-400 hover:bg-neutral-700 hover:text-neutral-200"
                        )}
                      >
                        {isNewVersion ? <Check className="w-3 h-3" /> : <Plus className="w-3 h-3" />}
                        New Version
                      </button>
                    </div>

                    {isNewVersion ? (
                      <input
                        type="text"
                        placeholder="e.g. 1.0.1"
                        value={newVersionName}
                        onChange={(e) => setNewVersionName(e.target.value)}
                        className="w-full bg-neutral-950 border border-indigo-500/30 rounded-2xl px-4 py-3 text-neutral-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500/50 transition-all animate-in slide-in-from-top-1 duration-200"
                        required
                      />
                    ) : (
                      <select
                        value={selectedVersion}
                        onChange={(e) => setSelectedVersion(e.target.value)}
                        className="w-full bg-neutral-950 border border-neutral-800 rounded-2xl px-4 py-3 text-neutral-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500/50 transition-all appearance-none cursor-pointer"
                        required
                      >
                        <option value="" disabled>Select a version</option>
                        {Object.keys(grouped[selectedApp] || {}).map(ver => (
                          <option key={ver} value={ver}>{ver}</option>
                        ))}
                      </select>
                    )}
                  </div>
                )}

                {isNewApp && (
                  <div className="flex flex-col gap-2 animate-in slide-in-from-top-2 duration-200">
                    <label className="text-sm font-medium text-neutral-300 ml-1">Version Name</label>
                    <input
                      type="text"
                      placeholder="e.g. 1.0.0"
                      value={newVersionName}
                      onChange={(e) => setNewVersionName(e.target.value)}
                      className="w-full bg-neutral-950 border border-neutral-800 rounded-2xl px-4 py-3 text-neutral-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500/50 transition-all"
                      required
                    />
                  </div>
                )}

                <div className="flex flex-col gap-2">
                  <label className="text-sm font-medium text-neutral-300 ml-1">Screenshots</label>
                  <div className="w-full border-2 border-dashed border-neutral-800 rounded-2xl bg-neutral-950/50 overflow-hidden transition-all">
                    {previews.length > 0 ? (
                      <div className="p-3">
                        <div className="flex gap-3 overflow-x-auto pb-2 custom-scrollbar">
                          {previews.map((url, i) => (
                            <div key={i} className="group/thumb relative flex-shrink-0 w-16 aspect-square rounded-lg overflow-hidden border border-neutral-800 bg-neutral-900 shadow-md transition-all hover:border-indigo-500/50">
                              <img 
                                src={url} 
                                className="w-full h-full object-cover cursor-zoom-in hover:scale-110 transition-transform duration-300" 
                                onClick={() => setViewImage(url)}
                              />
                              <button 
                                type="button"
                                onClick={() => removeFile(i)}
                                className="absolute top-1 right-1 p-0.5 bg-red-500 text-white rounded-md opacity-0 group-hover/thumb:opacity-100 transition-opacity hover:bg-red-600 shadow-lg"
                              >
                                <X className="w-3 h-3" />
                              </button>
                            </div>
                          ))}
                          <label className="flex-shrink-0 w-16 aspect-square rounded-lg border-2 border-dashed border-neutral-800 hover:border-indigo-500/50 hover:bg-indigo-500/5 flex flex-col items-center justify-center gap-1 cursor-pointer transition-all group">
                            <Plus className="w-4 h-4 text-neutral-500 group-hover:text-indigo-400 transition-colors" />
                            <span className="text-[8px] font-bold text-neutral-500 group-hover:text-neutral-400 uppercase tracking-wider">Add</span>
                            <input
                              type="file"
                              multiple
                              accept="image/*"
                              onChange={handleFileChange}
                              className="hidden"
                            />
                          </label>
                        </div>
                        <div className="mt-2 flex items-center justify-center gap-2 text-[10px] font-medium text-emerald-500 bg-emerald-500/10 py-1.5 rounded-lg border border-emerald-500/20">
                          <Check className="w-3 h-3" />
                          {previews.length} Files Ready
                        </div>
                      </div>
                    ) : (
                      <label className="w-full py-8 flex flex-col items-center justify-center gap-2 cursor-pointer group">
                        <input
                          type="file"
                          multiple
                          accept="image/*"
                          onChange={handleFileChange}
                          className="hidden"
                          required
                        />
                        <div className="p-2.5 bg-neutral-900 rounded-xl group-hover:bg-indigo-500/10 transition-colors">
                          <Plus className="w-5 h-5 text-neutral-500 group-hover:text-indigo-400 transition-colors" />
                        </div>
                        <div className="text-center">
                          <span className="block text-xs font-medium text-neutral-300 group-hover:text-neutral-200 transition-colors">Select Screenshots</span>
                        </div>
                      </label>
                    )}
                  </div>
                </div>
              </div>

              <div className="flex gap-4 pt-4">
                <button
                  type="button"
                  onClick={() => setShowUploadModal(false)}
                  className="flex-1 px-6 py-4 bg-neutral-800 hover:bg-neutral-700 text-neutral-300 rounded-2xl transition-all font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={uploading || !uploadFiles}
                  className="flex-1 px-6 py-4 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-2xl transition-all shadow-lg shadow-indigo-500/20 font-bold flex items-center justify-center gap-2"
                >
                  {uploading ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      Uploading...
                    </>
                  ) : (
                    <>
                      <Upload className="w-5 h-5" />
                      Confirm Upload
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      {viewImage && (
        <div 
          className="fixed inset-0 z-[100] flex items-start justify-center bg-black/90 backdrop-blur-md p-8 pt-24 animate-in fade-in duration-300 overflow-y-auto"
          onClick={() => setViewImage(null)}
        >
          <button 
            onClick={() => setViewImage(null)}
            className="absolute top-8 right-8 p-3 bg-neutral-800/50 hover:bg-neutral-700 text-white rounded-full transition-colors z-10"
          >
            <X className="w-6 h-6" />
          </button>
          <div 
            className="relative max-w-[80vw] max-h-[80vh] bg-neutral-900 border border-neutral-800 rounded-3xl shadow-2xl overflow-hidden p-2 animate-in zoom-in-95 duration-300"
            onClick={(e) => e.stopPropagation()}
          >
            <img 
              src={viewImage} 
              className="max-w-full max-h-[calc(80vh-1rem)] object-contain rounded-2xl shadow-inner"
            />
          </div>
        </div>
      )}
    </div>
  );
}
