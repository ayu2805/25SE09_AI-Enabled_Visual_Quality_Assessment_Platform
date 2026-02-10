import { useState, useEffect } from 'react';
import { api } from './api';

function App() {
  const [activeTab, setActiveTab] = useState('record');
  const [status, setStatus] = useState('');

  return (
    <div className="flex h-screen bg-gray-900 text-gray-100 font-mono">
      <div className="w-64 bg-gray-800 p-4 border-r border-gray-700">
        <h1 className="text-xl font-bold mb-8 text-blue-400">25SE09</h1>
        <nav className="space-y-2">
          {/* Add 'screenshots' to the tabs array */}
          {['record', 'monitor', 'compare', 'reports', 'screenshots'].map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`w-full text-left px-4 py-2 rounded ${
                activeTab === tab ? 'bg-blue-600' : 'hover:bg-gray-700'
              }`}
            >
              {tab.charAt(0).toUpperCase() + tab.slice(1)}
            </button>
          ))}
        </nav>
        <div className="mt-8 text-xs text-gray-500 border-t border-gray-700 pt-4">
          Status: <span className="text-yellow-400">{status || 'Idle'}</span>
        </div>
      </div>

      <div className="flex-1 p-8 overflow-auto">
        {activeTab === 'record' && <RecordPane setStatus={setStatus} />}
        {activeTab === 'monitor' && <MonitorPane setStatus={setStatus} />}
        {activeTab === 'compare' && <ComparePane setStatus={setStatus} />}
        {activeTab === 'reports' && <ReportsPane setStatus={setStatus} />}
        {activeTab === 'screenshots' && <ScreenshotsPane setStatus={setStatus} />}
      </div>
    </div>
  );
}

function RecordPane({ setStatus }) {
  const [testName, setTestName] = useState('');
  const [loading, setLoading] = useState(false);
  const [recordings, setRecordings] = useState([]);
  const [recordingsLoading, setRecordingsLoading] = useState(true);

  const getEffectiveName = () => testName.trim() || 'default_test';

  const fetchRecordings = async () => {
    try {
      const data = await api.getRecordings();
      setRecordings(data);
    } catch (err) {
      setStatus(`Error loading recordings: ${err.message}`);
    } finally {
      setRecordingsLoading(false);
    }
  };

  useEffect(() => {
    fetchRecordings();
  }, []);

  const handleStart = async () => {
    const name = getEffectiveName();
    setLoading(true);
    try {
      await api.startRecord(name);
      setStatus(`Recording ${name}...`);
    } catch (err) {
      setStatus(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleStop = async () => {
    setLoading(true);
    try {
      await api.stopRecord();
      setStatus('Recording saved.');
      fetchRecordings();
    } catch (err) {
      setStatus(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleReplay = async (name) => {
    const nameToUse = name || getEffectiveName();
    setLoading(true);
    try {
      await api.startReplay(nameToUse);
      setStatus(`Replaying ${nameToUse}...`);
    } catch (err) {
      setStatus(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="h-full flex gap-6">
      {/* Left side: Controls */}
      <div className="w-1/3 space-y-6">
        <h2 className="text-2xl font-bold">Record & Replay</h2>
        <div className="space-y-4 bg-gray-800 p-6 rounded-lg">
          <div>
            <label className="block text-sm mb-2">
              Test Name <span className="text-gray-500">(defaults to &quot;default_test&quot;)</span>
            </label>
            <input
              value={testName}
              onChange={(e) => setTestName(e.target.value)}
              className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 outline-none focus:border-blue-500"
              placeholder="default_test"
            />
          </div>
          <div className="flex gap-4">
            <button onClick={handleStart} disabled={loading} className="flex-1 bg-green-600 hover:bg-green-500 disabled:opacity-50 py-2 rounded">
              {loading ? '...' : 'Record'}
            </button>
            <button onClick={handleStop} disabled={loading} className="flex-1 bg-red-600 hover:bg-red-500 disabled:opacity-50 py-2 rounded">
              Stop
            </button>
          </div>
          <button onClick={() => handleReplay()} disabled={loading} className="w-full bg-blue-600 hover:bg-blue-500 disabled:opacity-50 py-2 rounded">
            {loading ? '...' : 'Replay'}
          </button>
        </div>
      </div>

      {/* Right side: Saved Recordings panel */}
      <div className="flex-1 bg-gray-800 rounded-lg overflow-hidden flex flex-col">
        <div className="p-4 bg-gray-700 font-bold flex items-center justify-between">
          <span>Saved Recordings</span>
          <button
            onClick={fetchRecordings}
            className="text-xs bg-gray-600 hover:bg-gray-500 px-3 py-1 rounded"
          >
            Refresh
          </button>
        </div>
        <div className="flex-1 overflow-auto p-2 space-y-2">
          {recordingsLoading ? (
            <div className="p-3 text-gray-500 text-center">Loading...</div>
          ) : recordings.length === 0 ? (
            <div className="p-3 text-gray-500 text-center">No recordings yet</div>
          ) : (
            recordings.map((r) => (
              <div
                key={r.id}
                className="p-3 bg-gray-700/50 hover:bg-gray-600 rounded border border-gray-600 flex items-center justify-between"
              >
                <div>
                  <div className="font-bold text-blue-300">{r.name}</div>
                  <div className="text-sm text-gray-400">
                    {r.event_count} event{r.event_count !== 1 ? 's' : ''}
                  </div>
                  <div className="text-xs text-gray-500">
                    {new Date(r.date).toLocaleString()}
                  </div>
                </div>
                <button
                  onClick={() => handleReplay(r.name)}
                  disabled={loading}
                  className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-sm px-4 py-1.5 rounded"
                >
                  Replay
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}

function MonitorPane({ setStatus }) {
  const [pkg, setPkg] = useState('');
  const [act, setAct] = useState('');
  const [loading, setLoading] = useState(false);

  const toggleMonitor = async (start) => {
    if (start && (!pkg || !act)) {
      setStatus('Fill in both package and activity fields');
      return;
    }
    setLoading(true);
    try {
      if (start) {
        await api.startMonitor(pkg, act);
        setStatus(`Monitoring ${pkg}...`);
      } else {
        await api.stopMonitor();
        setStatus('Monitoring stopped.');
      }
    } catch (err) {
      setStatus(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md space-y-6">
      <h2 className="text-2xl font-bold">Live Monitor</h2>
      <div className="space-y-4 bg-gray-800 p-6 rounded-lg">
        <input 
          value={pkg} onChange={(e) => setPkg(e.target.value)}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
          placeholder="Package (com.example.app)"
        />
        <input 
          value={act} onChange={(e) => setAct(e.target.value)}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
          placeholder="Activity (.MainActivity)"
        />
        <div className="flex gap-4">
          <button onClick={() => toggleMonitor(true)} disabled={loading} className="flex-1 bg-green-600 disabled:opacity-50 py-2 rounded">
            {loading ? '...' : 'Start'}
          </button>
          <button onClick={() => toggleMonitor(false)} disabled={loading} className="flex-1 bg-red-600 disabled:opacity-50 py-2 rounded">
            Stop
          </button>
        </div>
      </div>
    </div>
  );
}

function ComparePane({ setStatus }) {
  const [form, setForm] = useState({ pkg: '', v1: '', v2: '' });
  const [loading, setLoading] = useState(false);
  const [availableData, setAvailableData] = useState([]);
  const [dataLoading, setDataLoading] = useState(true);

  useEffect(() => {
    api.getAvailableData()
      .then(setAvailableData)
      .catch((err) => setStatus(`Error loading available data: ${err.message}`))
      .finally(() => setDataLoading(false));
  }, [setStatus]);

  const runCompare = async () => {
    setLoading(true);
    try {
      await api.startCompare(form.pkg, form.v1, form.v2);
      setStatus('Comparison queued...');
    } catch (err) {
      setStatus(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const grouped = availableData.reduce((acc, item) => {
    if (!acc[item.package]) acc[item.package] = [];
    acc[item.package].push(item.version);
    return acc;
  }, {});

  return (
    <div className="h-full flex gap-6">
      {/* Left side: Compare Form */}
      <div className="max-w-md space-y-6">
        <h2 className="text-2xl font-bold">Visual Comparison</h2>
        <div className="space-y-4 bg-gray-800 p-6 rounded-lg">
          <input 
            placeholder="Package" 
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
            onChange={(e) => setForm({...form, pkg: e.target.value})}
          />
          <div className="flex gap-4">
            <input 
              placeholder="Version 1 (e.g. 1.0.0)" 
              className="w-1/2 bg-gray-700 border border-gray-600 rounded px-3 py-2"
              onChange={(e) => setForm({...form, v1: e.target.value})}
            />
            <input 
              placeholder="Version 2 (e.g. 1.1.0)" 
              className="w-1/2 bg-gray-700 border border-gray-600 rounded px-3 py-2"
              onChange={(e) => setForm({...form, v2: e.target.value})}
            />
          </div>
          <button onClick={runCompare} disabled={loading} className="w-full bg-purple-600 hover:bg-purple-500 disabled:opacity-50 py-2 rounded">
            {loading ? 'Analyzing...' : 'Run Analysis'}
          </button>
        </div>
      </div>

      {/* Right side: Available Data Panel */}
      <div className="flex-1 bg-gray-800 rounded-lg overflow-hidden flex flex-col">
        <div className="p-4 bg-gray-700 font-bold">Available Data</div>
        <div className="flex-1 overflow-auto p-4">
          {dataLoading ? (
            <div className="text-gray-500 text-center py-4">Loading...</div>
          ) : availableData.length === 0 ? (
            <div className="text-gray-500 text-center py-4">No data available</div>
          ) : (
            <div className="space-y-4">
              {Object.entries(grouped).map(([pkg, versions]) => (
                <div key={pkg} className="bg-gray-700/50 rounded border border-gray-600 p-3">
                  <div className="font-bold text-blue-300 mb-2">{pkg}</div>
                  <div className="flex flex-wrap gap-2">
                    {versions.map((v) => (
                      <span
                        key={v}
                        className="text-sm bg-gray-600 text-gray-200 px-2 py-1 rounded"
                      >
                        v{v}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function ReportsPane({ setStatus }) {
  const [reports, setReports] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getReports()
      .then(setReports)
      .catch((err) => setStatus(`Error loading reports: ${err.message}`))
      .finally(() => setLoading(false));
  }, [setStatus]);

  const loadDetail = async (id) => {
    try {
      const detail = await api.getReportDetail(id);
      setSelected(detail);
    } catch (err) {
      setStatus(`Error loading report: ${err.message}`);
    }
  };

  return (
    <div className="h-full flex gap-6">
      <div className="w-1/3 bg-gray-800 rounded-lg overflow-hidden flex flex-col">
        <div className="p-4 bg-gray-700 font-bold">History</div>
        <div className="flex-1 overflow-auto p-2 space-y-2">
          {loading ? (
            <div className="p-3 text-gray-500 text-center">Loading...</div>
          ) : reports.length === 0 ? (
            <div className="p-3 text-gray-500 text-center">No reports yet</div>
          ) : (
            reports.map(r => (
              <div 
                key={r.id} 
                onClick={() => loadDetail(r.id)}
                className="p-3 bg-gray-700/50 hover:bg-gray-600 cursor-pointer rounded border border-gray-600"
              >
                <div className="font-bold text-blue-300">{r.package}</div>
                <div className="text-sm">{r.v1} vs {r.v2}</div>
                <div className="text-xs text-gray-500">{new Date(r.date).toLocaleString()}</div>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="flex-1 bg-gray-800 rounded-lg p-6 overflow-auto">
        {selected ? (
          <div>
            <h3 className="text-xl font-bold mb-4 border-b border-gray-600 pb-2">Analysis Report</h3>
            <pre className="whitespace-pre-wrap text-sm text-gray-300 bg-gray-900 p-4 rounded mb-6">
              {selected.report}
            </pre>
            
            <h4 className="font-bold mb-2">Diff Artifacts</h4>
            <div className="grid grid-cols-2 gap-4">
              {selected.artifacts.map(art => (
                <div key={art.id} className="bg-gray-700 p-2 rounded">
                  <div className="text-xs mb-1 text-gray-400">{art.name}</div>
                  <img src={api.getArtifactUrl(art.id)} alt={art.name} className="w-full rounded border border-gray-600" />
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div className="h-full flex items-center justify-center text-gray-500">
            Select a report to view details
          </div>
        )}
      </div>
    </div>
  );
}

function ScreenshotsPane({ setStatus }) {
  const [screenshots, setScreenshots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState({ pkg: '', version: '' });
  const [selectedImg, setSelectedImg] = useState(null);

  useEffect(() => {
    api.getScreenshots()
      .then(setScreenshots)
      .catch((err) => setStatus(`Error loading screenshots: ${err.message}`))
      .finally(() => setLoading(false));
  }, [setStatus]);

  const filtered = screenshots.filter((s) => {
    const matchPkg = !filter.pkg || s.package.toLowerCase().includes(filter.pkg.toLowerCase());
    const matchVer = !filter.version || s.version.toLowerCase().includes(filter.version.toLowerCase());
    return matchPkg && matchVer;
  });

  // Group screenshots by package + version
  const grouped = filtered.reduce((acc, s) => {
    const key = `${s.package} — v${s.version}`;
    if (!acc[key]) acc[key] = [];
    acc[key].push(s);
    return acc;
  }, {});

  return (
    <div className="h-full flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Screenshots</h2>
        <span className="text-sm text-gray-400">
          {filtered.length} screenshot{filtered.length !== 1 ? 's' : ''}
        </span>
      </div>

      {/* Filters */}
      <div className="flex gap-4">
        <input
          placeholder="Filter by package..."
          value={filter.pkg}
          onChange={(e) => setFilter({ ...filter, pkg: e.target.value })}
          className="flex-1 bg-gray-700 border border-gray-600 rounded px-3 py-2"
        />
        <input
          placeholder="Filter by version..."
          value={filter.version}
          onChange={(e) => setFilter({ ...filter, version: e.target.value })}
          className="w-48 bg-gray-700 border border-gray-600 rounded px-3 py-2"
        />
      </div>

      {/* Screenshot Grid */}
      <div className="flex-1 overflow-auto">
        {loading ? (
          <div className="text-gray-500 text-center py-8">Loading...</div>
        ) : Object.keys(grouped).length === 0 ? (
          <div className="text-gray-500 text-center py-8">No screenshots found</div>
        ) : (
          Object.entries(grouped).map(([group, items]) => (
            <div key={group} className="mb-8">
              <h3 className="text-lg font-semibold text-blue-300 mb-3 border-b border-gray-700 pb-2">
                {group}
              </h3>
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
                {items.map((s) => (
                  <div
                    key={s.id}
                    onClick={() => setSelectedImg(s)}
                    className="cursor-pointer bg-gray-800 rounded-lg border border-gray-700 hover:border-blue-500 overflow-hidden transition-colors"
                  >
                    <img
                      src={api.getScreenshotUrl(s.id)}
                      alt={`${s.package} v${s.version}`}
                      className="w-full h-48 object-contain bg-black"
                      loading="lazy"
                    />
                    <div className="p-2">
                      <div className="text-xs text-gray-400 truncate">{s.image_hash}</div>
                      <div className="text-xs text-gray-500">
                        {new Date(s.date).toLocaleString()}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))
        )}
      </div>

      {/* Lightbox Modal */}
      {selectedImg && (
        <div
          className="fixed inset-0 bg-black/80 flex items-center justify-center z-50"
          onClick={() => setSelectedImg(null)}
        >
          <div
            className="relative max-w-4xl max-h-[90vh] bg-gray-900 rounded-lg overflow-hidden border border-gray-700"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between p-4 bg-gray-800">
              <div>
                <span className="font-bold text-blue-300">{selectedImg.package}</span>
                <span className="text-gray-400 ml-2">v{selectedImg.version}</span>
              </div>
              <button
                onClick={() => setSelectedImg(null)}
                className="text-gray-400 hover:text-white text-xl px-2"
              >
                ✕
              </button>
            </div>
            <img
              src={api.getScreenshotUrl(selectedImg.id)}
              alt={`${selectedImg.package} v${selectedImg.version}`}
              className="max-h-[75vh] w-auto mx-auto"
            />
            <div className="p-3 bg-gray-800 text-sm text-gray-400 flex justify-between">
              <span>Hash: {selectedImg.image_hash}</span>
              <span>{new Date(selectedImg.date).toLocaleString()}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;