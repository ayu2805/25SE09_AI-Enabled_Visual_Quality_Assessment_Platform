import { useState, useEffect } from 'react';
import { api } from './api';

function ConfirmDialog({ message, onConfirm, onCancel }) {
  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
      <div className="bg-gray-800 border border-gray-600 rounded-lg p-6 max-w-sm w-full mx-4">
        <p className="text-gray-200 mb-6">{message}</p>
        <div className="flex gap-3 justify-end">
          <button
            onClick={onCancel}
            className="px-4 py-2 bg-gray-600 hover:bg-gray-500 rounded text-sm"
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            className="px-4 py-2 bg-red-600 hover:bg-red-500 rounded text-sm"
          >
            Delete
          </button>
        </div>
      </div>
    </div>
  );
}

function App() {
  const [activeTab, setActiveTab] = useState('monitor');
  const [status, setStatus] = useState('');

  return (
    <div className="flex h-screen bg-gray-900 text-gray-100 font-mono">
      <div className="w-64 bg-gray-800 p-4 border-r border-gray-700">
        <h1 className="text-xl font-bold mb-8 text-blue-400">25SE09</h1>
        <nav className="space-y-2">
          {['monitor', 'compare', 'reports', 'screenshots'].map((tab) => (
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
        {activeTab === 'monitor' && <MonitorPane setStatus={setStatus} />}
        {activeTab === 'compare' && <ComparePane setStatus={setStatus} />}
        {activeTab === 'reports' && <ReportsPane setStatus={setStatus} />}
        {activeTab === 'screenshots' && <ScreenshotsPane setStatus={setStatus} />}
      </div>
    </div>
  );
}

function MonitorPane({ setStatus }) {
  const [flowName, setFlowName] = useState('default_flow');
  const [yamlContent, setYamlContent] = useState('');
  const [selectedFlowId, setSelectedFlowId] = useState(null);
  const [flows, setFlows] = useState([]);
  const [flowsLoading, setFlowsLoading] = useState(true);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(null);

  const extractAppId = (content) => {
    const match = content.match(/^\s*appId\s*:\s*(\S+)/m);
    return match ? match[1] : null;
  };

  const detectedAppId = extractAppId(yamlContent);

  const fetchFlows = async () => {
    try {
      const data = await api.getFlows();
      setFlows(data);
    } catch (err) {
      setStatus(`Error loading flows: ${err.message}`);
    } finally {
      setFlowsLoading(false);
    }
  };

  useEffect(() => {
    fetchFlows();
  }, []);

  const handleNewFlow = () => {
    setSelectedFlowId(null);
    setFlowName('default_flow');
    setYamlContent('');
  };

  const handleSelectFlow = (flow) => {
    setSelectedFlowId(flow.id);
    setFlowName(flow.name);
    setYamlContent(flow.content);
  };

  const handleSaveFlow = async () => {
    if (!flowName.trim()) {
      setStatus('Please enter a flow name.');
      return;
    }
    if (!yamlContent.trim()) {
      setStatus('YAML content cannot be empty.');
      return;
    }
    if (!detectedAppId) {
      setStatus('YAML must contain an appId line (e.g. appId: com.example.app)');
      return;
    }
    setSaving(true);
    try {
      if (selectedFlowId) {
        await api.updateFlow(selectedFlowId, flowName.trim(), yamlContent);
        setStatus(`Flow "${flowName.trim()}" updated.`);
      } else {
        const result = await api.createFlow(flowName.trim(), yamlContent);
        setSelectedFlowId(result.id);
        setStatus(`Flow "${flowName.trim()}" saved.`);
      }
      fetchFlows();
    } catch (err) {
      setStatus(`Error saving flow: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteFlow = async (id) => {
    try {
      await api.deleteFlow(id);
      setStatus('Flow deleted.');
      setFlows((prev) => prev.filter((f) => f.id !== id));
      if (selectedFlowId === id) {
        handleNewFlow();
      }
    } catch (err) {
      setStatus(`Error deleting flow: ${err.message}`);
    } finally {
      setConfirmDelete(null);
    }
  };

  const handleRunFlow = async () => {
    if (!selectedFlowId) {
      setStatus('Please save the flow first before running.');
      return;
    }
    if (!detectedAppId) {
      setStatus('YAML must contain an appId line (e.g. appId: com.example.app)');
      return;
    }
    setLoading(true);
    try {
      const result = await api.startMonitor(selectedFlowId);
      setStatus(`Running Maestro flow "${flowName}" for ${result.package}...`);
    } catch (err) {
      setStatus(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleStop = async () => {
    setLoading(true);
    try {
      await api.stopMonitor();
      setStatus('Monitoring stopped.');
    } catch (err) {
      setStatus(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="h-full flex gap-6">
      {confirmDelete && (
        <ConfirmDialog
          message={`Delete flow "${confirmDelete.name}"?`}
          onConfirm={() => handleDeleteFlow(confirmDelete.id)}
          onCancel={() => setConfirmDelete(null)}
        />
      )}

      <div className="flex-1 flex flex-col gap-4 min-w-0">
        <h2 className="text-2xl font-bold">Maestro Monitor</h2>
        <div className="space-y-3 bg-gray-800 p-4 rounded-lg">
          <div className="flex items-center gap-4 text-sm">
            <span className="text-gray-400">Detected appId:</span>
            {detectedAppId ? (
              <span className="text-green-400 font-mono">{detectedAppId}</span>
            ) : (
              <span className="text-yellow-500 italic">None — add an appId line to your YAML</span>
            )}
          </div>
          <div className="text-xs text-gray-500">
            Version is auto-detected from the connected device when the flow runs.
          </div>
          <div className="flex gap-4">
            <button
              onClick={handleRunFlow}
              disabled={loading || !selectedFlowId || !detectedAppId}
              className="flex-1 bg-green-600 hover:bg-green-500 disabled:opacity-50 py-2 rounded"
            >
              {loading ? '...' : `Run Flow${selectedFlowId && flowName ? ` "${flowName}"` : ''}`}
            </button>
            <button
              onClick={handleStop}
              disabled={loading}
              className="flex-1 bg-red-600 hover:bg-red-500 disabled:opacity-50 py-2 rounded"
            >
              Stop
            </button>
          </div>
        </div>

        <div className="flex-1 flex flex-col bg-gray-800 rounded-lg overflow-hidden">
          <div className="flex items-center gap-3 p-3 bg-gray-700">
            <input
              value={flowName}
              onChange={(e) => setFlowName(e.target.value)}
              className="flex-1 bg-gray-600 border border-gray-500 rounded px-3 py-1.5 text-sm outline-none focus:border-blue-500"
              placeholder="Flow name (e.g. login_flow)"
            />
            <button
              onClick={handleSaveFlow}
              disabled={saving}
              className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-sm px-4 py-1.5 rounded"
            >
              {saving ? '...' : selectedFlowId ? 'Update' : 'Save'}
            </button>
            {selectedFlowId && (
              <button
                onClick={handleNewFlow}
                className="bg-gray-600 hover:bg-gray-500 text-sm px-4 py-1.5 rounded"
                title="New flow"
              >
                + New
              </button>
            )}
          </div>
          <textarea
            value={yamlContent}
            onChange={(e) => setYamlContent(e.target.value)}
            className="flex-1 bg-gray-950 text-gray-200 p-4 font-mono text-sm outline-none resize-none"
            placeholder={`# Write your Maestro YAML flow here\nappId: com.example.app\n---\n- launchApp\n- tapOn: "Login"\n- takeScreenshot: login_screen`}
            spellCheck={false}
          />
        </div>
      </div>

      <div className="w-72 bg-gray-800 rounded-lg overflow-hidden flex flex-col flex-shrink-0">
        <div className="p-4 bg-gray-700 font-bold flex items-center justify-between">
          <span>Saved Flows</span>
          <button
            onClick={fetchFlows}
            className="text-xs bg-gray-600 hover:bg-gray-500 px-3 py-1 rounded"
          >
            Refresh
          </button>
        </div>
        <div className="flex-1 overflow-auto p-2 space-y-2">
          {flowsLoading ? (
            <div className="p-3 text-gray-500 text-center">Loading...</div>
          ) : flows.length === 0 ? (
            <div className="p-3 text-gray-500 text-center text-sm">
              No saved flows yet.<br />Write YAML and click Save.
            </div>
          ) : (
            flows.map((f) => {
              const flowAppId = extractAppId(f.content);
              return (
                <div
                  key={f.id}
                  className={`p-3 rounded border flex items-center justify-between group cursor-pointer transition-colors ${
                    selectedFlowId === f.id
                      ? 'bg-blue-600/20 border-blue-500'
                      : 'bg-gray-700/50 border-gray-600 hover:bg-gray-600'
                  }`}
                  onClick={() => handleSelectFlow(f)}
                >
                  <div className="min-w-0 flex-1">
                    <div className="font-bold text-blue-300 truncate">{f.name}</div>
                    {flowAppId && (
                      <div className="text-xs text-gray-400 font-mono truncate">{flowAppId}</div>
                    )}
                    <div className="text-xs text-gray-500">
                      {new Date(f.date).toLocaleString()}
                    </div>
                  </div>
                  <button
                    onClick={(e) => { e.stopPropagation(); setConfirmDelete(f); }}
                    className="bg-red-600/80 hover:bg-red-500 text-sm px-2 py-1 rounded opacity-0 group-hover:opacity-100 transition-opacity ml-2 flex-shrink-0"
                    title="Delete flow"
                  >
                    ✕
                  </button>
                </div>
              );
            })
          )}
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
  const [mismatchWarning, setMismatchWarning] = useState(null);

  useEffect(() => {
    api.getAvailableData()
      .then(setAvailableData)
      .catch((err) => setStatus(`Error loading available data: ${err.message}`))
      .finally(() => setDataLoading(false));
  }, [setStatus]);

  const executeCompare = async () => {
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

  const runCompare = async () => {
    if (!form.pkg || !form.v1 || !form.v2) {
      setStatus('Please select a package and both versions.');
      return;
    }

    if (form.v1 === form.v2) {
      setStatus('Please select two different versions to compare.');
      return;
    }

    setLoading(true);
    try {
      const [count1, count2] = await Promise.all([
        api.getScreenshotCount(form.pkg, form.v1),
        api.getScreenshotCount(form.pkg, form.v2),
      ]);

      if (count1.count === 0 || count2.count === 0) {
        setStatus(
          `No screenshots found for ${count1.count === 0 ? form.v1 : form.v2}. ` +
          `Cannot run comparison.`
        );
        setLoading(false);
        return;
      }

      if (count1.count !== count2.count) {
        setMismatchWarning({
          v1Count: count1.count,
          v2Count: count2.count,
        });
        setLoading(false);
        return;
      }

      await executeCompare();
    } catch (err) {
      setStatus(`Error: ${err.message}`);
      setLoading(false);
    }
  };

  const handleMismatchCancel = () => {
    setMismatchWarning(null);
    setStatus('Comparison cancelled.');
  };

  const packages = [...new Set(availableData.map((d) => d.package))];
  const versionsForPkg = availableData
    .filter((d) => d.package === form.pkg)
    .map((d) => d.version);

  const grouped = availableData.reduce((acc, item) => {
    if (!acc[item.package]) acc[item.package] = [];
    acc[item.package].push(item.version);
    return acc;
  }, {});

  return (
    <div className="h-full flex gap-6">
      {mismatchWarning && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
          <div className="bg-gray-800 border border-red-500 rounded-lg p-6 max-w-md w-full mx-4">
            <div className="flex items-start gap-3 mb-4">
              <div>
                <h3 className="text-lg font-bold text-red-400">Screenshot Count Mismatch</h3>
                <p className="text-gray-300 text-sm mt-2">
                  The two versions have a different number of screenshots:
                </p>
                <div className="mt-3 space-y-1 text-sm">
                  <div className="flex justify-between bg-gray-700/50 rounded px-3 py-2">
                    <span className="text-gray-400">Version {form.v1}:</span>
                    <span className="font-bold text-blue-300">{mismatchWarning.v1Count} screenshot{mismatchWarning.v1Count !== 1 ? 's' : ''}</span>
                  </div>
                  <div className="flex justify-between bg-gray-700/50 rounded px-3 py-2">
                    <span className="text-gray-400">Version {form.v2}:</span>
                    <span className="font-bold text-blue-300">{mismatchWarning.v2Count} screenshot{mismatchWarning.v2Count !== 1 ? 's' : ''}</span>
                  </div>
                </div>
                <p className="text-gray-400 text-xs mt-3">
                  Delete unwanted screenshot{Math.abs(mismatchWarning.v1Count - mismatchWarning.v2Count) !== 1 ? 's' : ''} from
                  version {mismatchWarning.v1Count > mismatchWarning.v2Count ? form.v1 : form.v2} and try again.
                </p>
              </div>
            </div>
            <div className="flex gap-3 justify-end">
              <button
                onClick={handleMismatchCancel}
                className="px-4 py-2 bg-gray-600 hover:bg-gray-500 rounded text-sm"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="w-125 space-y-6">
        <h2 className="text-2xl font-bold">Visual Comparison</h2>
        <div className="space-y-4 bg-gray-800 p-6 rounded-lg">
          {dataLoading ? (
            <div className="text-gray-500 text-center py-4">Loading available data...</div>
          ) : packages.length === 0 ? (
            <div className="text-gray-500 text-center py-4">
              No screenshot data available yet.<br />
              <span className="text-xs">Run a Maestro flow first to capture screenshots.</span>
            </div>
          ) : (
            <>
              <div>
                <label className="block text-sm mb-2">Package</label>
                <select
                  value={form.pkg}
                  onChange={(e) => setForm({ pkg: e.target.value, v1: '', v2: '' })}
                  className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 outline-none focus:border-blue-500"
                >
                  <option value="">Select a package...</option>
                  {packages.map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
              </div>
              {form.pkg && (
                <>
                  <div className="flex gap-4">
                    <div className="flex-1">
                      <label className="block text-sm mb-2">Version 1</label>
                      <select
                        value={form.v1}
                        onChange={(e) => setForm({ ...form, v1: e.target.value })}
                        className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 outline-none focus:border-blue-500"
                      >
                        <option value="">Select version...</option>
                        {versionsForPkg.map((v) => (
                          <option key={v} value={v}>{v}</option>
                        ))}
                      </select>
                    </div>
                    <div className="flex-1">
                      <label className="block text-sm mb-2">Version 2</label>
                      <select
                        value={form.v2}
                        onChange={(e) => setForm({ ...form, v2: e.target.value })}
                        className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 outline-none focus:border-blue-500"
                      >
                        <option value="">Select version...</option>
                        {versionsForPkg.filter((v) => v !== form.v1).map((v) => (
                          <option key={v} value={v}>{v}</option>
                        ))}
                      </select>
                    </div>
                  </div>
                  <button onClick={runCompare} disabled={loading || !form.v1 || !form.v2} className="w-full bg-purple-600 hover:bg-purple-500 disabled:opacity-50 py-2 rounded">
                    {loading ? 'Analyzing...' : 'Run Analysis'}
                  </button>
                </>
              )}
            </>
          )}
        </div>
      </div>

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
                        {v}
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
  const [confirmDelete, setConfirmDelete] = useState(null);

  const [reportExpanded, setReportExpanded] = useState(false);
  const [parsedChanges, setParsedChanges] = useState([]);
  const [changeLabels, setChangeLabels] = useState({});
  const [savingLabels, setSavingLabels] = useState(false);
  const [collapsedScreens, setCollapsedScreens] = useState({});

  const fetchReports = () => {
    setLoading(true);
    api.getReports()
      .then(setReports)
      .catch((err) => setStatus(`Error loading reports: ${err.message}`))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchReports();
  }, [setStatus]);

  const parseReportChanges = (reportText) => {
    const lines = reportText.split('\n');
    const changes = [];
    let currentScreen = 0;

    for (const line of lines) {
      const trimmed = line.trim();

      const screenMatch = trimmed.match(/^Screen\s+(\d+)\s*:/i);
      if (screenMatch) {
        currentScreen = parseInt(screenMatch[1], 10);
        continue;
      }

      const changeMatch = trimmed.match(/^(\d+)[.)]\s+(.+)/);
      if (changeMatch && currentScreen > 0) {
        changes.push({
          screen: currentScreen,
          number: parseInt(changeMatch[1], 10),
          text: changeMatch[2].trim(),
        });
      }
    }

    return changes;
  };

  const loadDetail = async (id) => {
    try {
      const detail = await api.getReportDetail(id);
      setSelected({ ...detail, id });

      const changes = parseReportChanges(detail.report);
      setParsedChanges(changes);

      try {
        const savedLabels = await api.getReportLabels(id);
        const labelMap = {};
        savedLabels.forEach((l) => {
          labelMap[`${l.screen_number}-${l.change_number}`] = l.label;
        });
        changes.forEach((c) => {
          const key = `${c.screen}-${c.number}`;
          if (!labelMap[key]) labelMap[key] = 'needs_review';
        });
        setChangeLabels(labelMap);
      } catch {
        const labelMap = {};
        changes.forEach((c) => {
          labelMap[`${c.screen}-${c.number}`] = 'needs_review';
        });
        setChangeLabels(labelMap);
      }

      setReportExpanded(false);
      setCollapsedScreens({});
    } catch (err) {
      setStatus(`Error loading report: ${err.message}`);
    }
  };

  const handleLabelChange = (screen, number, label) => {
    setChangeLabels((prev) => ({
      ...prev,
      [`${screen}-${number}`]: label,
    }));
  };

  const handleSaveLabels = async () => {
    if (!selected?.id) return;
    setSavingLabels(true);
    try {
      const labels = parsedChanges.map((c) => ({
        screen_number: c.screen,
        change_number: c.number,
        change_text: c.text,
        label: changeLabels[`${c.screen}-${c.number}`] || 'needs_review',
      }));
      await api.saveReportLabels(selected.id, labels);
      setStatus('Labels saved successfully.');
    } catch (err) {
      setStatus(`Error saving labels: ${err.message}`);
    } finally {
      setSavingLabels(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteReport(id);
      setStatus('Report deleted.');
      setReports((prev) => prev.filter((r) => r.id !== id));
      if (selected && confirmDelete?.id === id) {
        setSelected(null);
        setParsedChanges([]);
        setChangeLabels({});
      }
    } catch (err) {
      setStatus(`Error deleting report: ${err.message}`);
    } finally {
      setConfirmDelete(null);
    }
  };

  const toggleScreen = (screenNum) => {
    setCollapsedScreens((prev) => ({
      ...prev,
      [screenNum]: !prev[screenNum],
    }));
  };

  const changesByScreen = parsedChanges.reduce((acc, c) => {
    if (!acc[c.screen]) acc[c.screen] = [];
    acc[c.screen].push(c);
    return acc;
  }, {});

  const labelCounts = Object.values(changeLabels).reduce(
    (acc, label) => {
      acc[label] = (acc[label] || 0) + 1;
      return acc;
    },
    {}
  );

  const LABEL_OPTIONS = [
    { value: 'bug', label: '🐛 Bug', color: 'bg-red-600', textColor: 'text-red-300', borderColor: 'border-red-500' },
    { value: 'expected', label: '✅ Expected', color: 'bg-green-600', textColor: 'text-green-300', borderColor: 'border-green-500' },
    { value: 'needs_review', label: '🔍 Needs Review', color: 'bg-yellow-600', textColor: 'text-yellow-300', borderColor: 'border-yellow-500' },
  ];

  const getLabelStyle = (label) => LABEL_OPTIONS.find((l) => l.value === label) || LABEL_OPTIONS[2];

  return (
    <div className="h-full flex gap-6">
      {confirmDelete && (
        <ConfirmDialog
          message={`Delete report for ${confirmDelete.package} (${confirmDelete.v1} vs ${confirmDelete.v2})?`}
          onConfirm={() => handleDelete(confirmDelete.id)}
          onCancel={() => setConfirmDelete(null)}
        />
      )}

      <div className="w-1/3 bg-gray-800 rounded-lg overflow-hidden flex flex-col">
        <div className="p-4 bg-gray-700 font-bold flex items-center justify-between">
          <span>History</span>
          <button
            onClick={fetchReports}
            className="text-xs bg-gray-600 hover:bg-gray-500 px-3 py-1 rounded"
          >
            Refresh
          </button>
        </div>
        <div className="flex-1 overflow-auto p-2 space-y-2">
          {loading ? (
            <div className="p-3 text-gray-500 text-center">Loading...</div>
          ) : reports.length === 0 ? (
            <div className="p-3 text-gray-500 text-center">No reports yet</div>
          ) : (
            reports.map((r) => (
              <div
                key={r.id}
                className="p-3 bg-gray-700/50 hover:bg-gray-600 rounded border border-gray-600 flex items-center justify-between group"
              >
                <div className="cursor-pointer flex-1" onClick={() => loadDetail(r.id)}>
                  <div className="font-bold text-blue-300">{r.package}</div>
                  <div className="text-sm">{r.v1} vs {r.v2}</div>
                  <div className="text-xs text-gray-500">{new Date(r.date).toLocaleString()}</div>
                </div>
                <button
                  onClick={(e) => { e.stopPropagation(); setConfirmDelete(r); }}
                  className="bg-red-600/80 hover:bg-red-500 text-sm px-2 py-1 rounded opacity-0 group-hover:opacity-100 transition-opacity ml-2"
                  title="Delete report"
                >
                  ✕
                </button>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="flex-1 bg-gray-800 rounded-lg p-6 overflow-auto">
        {selected ? (
          <div className="space-y-6">
            <div className="border border-gray-600 rounded-lg overflow-hidden">
              <button
                onClick={() => setReportExpanded(!reportExpanded)}
                className="w-full flex items-center justify-between p-4 bg-gray-700 hover:bg-gray-600 transition-colors"
              >
                <h3 className="text-xl font-bold">Analysis Report</h3>
                <div className="flex items-center gap-3">
                  <span className="text-xs text-gray-400">
                    {reportExpanded ? 'Click to minimize' : 'Click to expand'}
                  </span>
                  <span className="text-lg">{reportExpanded ? '▲' : '▼'}</span>
                </div>
              </button>
              {reportExpanded && (
                <div className="p-4">
                  <pre className="whitespace-pre-wrap text-sm text-gray-300 bg-gray-900 p-4 rounded">
                    {selected.report}
                  </pre>
                </div>
              )}
            </div>

            {parsedChanges.length > 0 && (
              <div className="border border-gray-600 rounded-lg overflow-hidden">
                <div className="p-4 bg-gray-700 flex items-center justify-between">
                  <div>
                    <h3 className="text-lg font-bold">Review Changes</h3>
                    <p className="text-xs text-gray-400 mt-1">
                      Label each detected change as Bug, Expected, or Needs Review
                    </p>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="flex gap-2 text-xs">
                      <span className="bg-red-600/30 text-red-300 px-2 py-1 rounded">
                        🐛 {labelCounts.bug || 0}
                      </span>
                      <span className="bg-green-600/30 text-green-300 px-2 py-1 rounded">
                        ✅ {labelCounts.expected || 0}
                      </span>
                      <span className="bg-yellow-600/30 text-yellow-300 px-2 py-1 rounded">
                        🔍 {labelCounts.needs_review || 0}
                      </span>
                    </div>
                    <button
                      onClick={handleSaveLabels}
                      disabled={savingLabels}
                      className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-sm px-4 py-2 rounded font-bold"
                    >
                      {savingLabels ? 'Saving...' : 'Save Labels'}
                    </button>
                  </div>
                </div>

                <div className="p-4 space-y-4">
                  {Object.entries(changesByScreen).map(([screenNum, changes]) => (
                    <div key={screenNum} className="border border-gray-600 rounded-lg overflow-hidden">
                      <button
                        onClick={() => toggleScreen(screenNum)}
                        className="w-full flex items-center justify-between p-3 bg-gray-700/50 hover:bg-gray-600/50 transition-colors"
                      >
                        <div className="flex items-center gap-3">
                          <span className="font-bold text-blue-300">Screen {screenNum}</span>
                          <span className="text-xs text-gray-400">
                            {changes.length} change{changes.length !== 1 ? 's' : ''}
                          </span>
                          <div className="flex gap-1 text-xs">
                            {(() => {
                              const screenCounts = changes.reduce((acc, c) => {
                                const lbl = changeLabels[`${c.screen}-${c.number}`] || 'needs_review';
                                acc[lbl] = (acc[lbl] || 0) + 1;
                                return acc;
                              }, {});
                              return (
                                <>
                                  {screenCounts.bug > 0 && <span className="text-red-400">🐛{screenCounts.bug}</span>}
                                  {screenCounts.expected > 0 && <span className="text-green-400">✅{screenCounts.expected}</span>}
                                  {screenCounts.needs_review > 0 && <span className="text-yellow-400">🔍{screenCounts.needs_review}</span>}
                                </>
                              );
                            })()}
                          </div>
                        </div>
                        <span className="text-sm">{collapsedScreens[screenNum] ? '▶' : '▼'}</span>
                      </button>

                      {!collapsedScreens[screenNum] && (
                        <div className="divide-y divide-gray-700">
                          {changes.map((c) => {
                            const key = `${c.screen}-${c.number}`;
                            const currentLabel = changeLabels[key] || 'needs_review';
                            const style = getLabelStyle(currentLabel);
                            return (
                              <div
                                key={key}
                                className={`p-3 flex items-start gap-3 border-l-4 ${style.borderColor} bg-gray-800/50`}
                              >
                                <span className="text-xs text-gray-500 font-mono mt-1 min-w-[2rem]">
                                  #{c.number}
                                </span>
                                <p className="flex-1 text-sm text-gray-300">{c.text}</p>
                                <div className="flex gap-1 flex-shrink-0">
                                  {LABEL_OPTIONS.map((opt) => (
                                    <button
                                      key={opt.value}
                                      onClick={() => handleLabelChange(c.screen, c.number, opt.value)}
                                      className={`text-xs px-2 py-1 rounded transition-all ${
                                        currentLabel === opt.value
                                          ? `${opt.color} text-white font-bold ring-2 ring-white/30`
                                          : 'bg-gray-700 text-gray-400 hover:bg-gray-600'
                                      }`}
                                      title={opt.label}
                                    >
                                      {opt.label}
                                    </button>
                                  ))}
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div>
              <h4 className="font-bold mb-2">Approximate Diff Artifacts</h4>
              <div className="grid grid-cols-2 gap-4">
                {selected.artifacts.map((art) => (
                  <div key={art.id} className="bg-gray-700 p-2 rounded">
                    <div className="text-xs mb-1 text-gray-400">{art.name}</div>
                    <img src={api.getArtifactUrl(art.id)} alt={art.name} className="w-full rounded border border-gray-600" />
                  </div>
                ))}
              </div>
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
  const [confirmDelete, setConfirmDelete] = useState(null);
  const [confirmBulkDelete, setConfirmBulkDelete] = useState(null);

  const fetchScreenshots = () => {
    setLoading(true);
    api.getScreenshots()
      .then(setScreenshots)
      .catch((err) => setStatus(`Error loading screenshots: ${err.message}`))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchScreenshots();
  }, [setStatus]);

  const handleDelete = async (id) => {
    try {
      await api.deleteScreenshot(id);
      setStatus('Screenshot deleted.');
      setScreenshots((prev) => prev.filter((s) => s.id !== id));
      if (selectedImg?.id === id) setSelectedImg(null);
    } catch (err) {
      setStatus(`Error deleting screenshot: ${err.message}`);
    } finally {
      setConfirmDelete(null);
    }
  };

  const handleBulkDelete = async (pkg, version) => {
    try {
      const result = await api.deleteScreenshotsBulk(pkg, version);
      setStatus(`Deleted ${result.count} screenshot(s).`);
      fetchScreenshots();
    } catch (err) {
      setStatus(`Error deleting screenshots: ${err.message}`);
    } finally {
      setConfirmBulkDelete(null);
    }
  };

  const filtered = screenshots.filter((s) => {
    const matchPkg = !filter.pkg || s.package.toLowerCase().includes(filter.pkg.toLowerCase());
    const matchVer = !filter.version || s.version.toLowerCase().includes(filter.version.toLowerCase());
    return matchPkg && matchVer;
  });

  const grouped = filtered.reduce((acc, s) => {
    const key = `${s.package} — ${s.version}`;
    if (!acc[key]) acc[key] = { items: [], package: s.package, version: s.version };
    acc[key].items.push(s);
    return acc;
  }, {});

  return (
    <div className="h-full flex flex-col gap-6">
      {confirmDelete && (
        <ConfirmDialog
          message="Delete this screenshot?"
          onConfirm={() => handleDelete(confirmDelete.id)}
          onCancel={() => setConfirmDelete(null)}
        />
      )}
      {confirmBulkDelete && (
        <ConfirmDialog
          message={`Delete all screenshots for ${confirmBulkDelete.package} ${confirmBulkDelete.version}?`}
          onConfirm={() => handleBulkDelete(confirmBulkDelete.package, confirmBulkDelete.version)}
          onCancel={() => setConfirmBulkDelete(null)}
        />
      )}

      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Screenshots</h2>
        <span className="text-sm text-gray-400">
          {filtered.length} screenshot{filtered.length !== 1 ? 's' : ''}
        </span>
      </div>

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
        <button
          onClick={fetchScreenshots}
          className="bg-gray-600 hover:bg-gray-500 px-4 py-2 rounded text-sm"
        >
          Refresh
        </button>
      </div>

      <div className="flex-1 overflow-auto">
        {loading ? (
          <div className="text-gray-500 text-center py-8">Loading...</div>
        ) : Object.keys(grouped).length === 0 ? (
          <div className="text-gray-500 text-center py-8">No screenshots found</div>
        ) : (
          Object.entries(grouped).map(([group, { items, package: pkg, version }]) => (
            <div key={group} className="mb-8">
              <div className="flex items-center justify-between mb-3 border-b border-gray-700 pb-2">
                <h3 className="text-lg font-semibold text-blue-300">
                  {group}
                </h3>
                <button
                  onClick={() => setConfirmBulkDelete({ package: pkg, version })}
                  className="text-xs bg-red-600/80 hover:bg-red-500 px-3 py-1 rounded"
                >
                  Delete Group ({items.length})
                </button>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
                {items.map((s) => (
                  <div
                    key={s.id}
                    className="relative group cursor-pointer bg-gray-800 rounded-lg border border-gray-700 hover:border-blue-500 overflow-hidden transition-colors"
                  >
                    <div onClick={() => setSelectedImg(s)}>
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
                    <button
                      onClick={(e) => { e.stopPropagation(); setConfirmDelete(s); }}
                      className="absolute top-2 right-2 bg-red-600/90 hover:bg-red-500 text-white text-xs w-6 h-6 rounded-full flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"
                      title="Delete screenshot"
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            </div>
          ))
        )}
      </div>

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
                <span className="text-gray-400 ml-2">{selectedImg.version}</span>
              </div>
              <div className="flex items-center gap-3">
                <button
                  onClick={() => { setConfirmDelete(selectedImg); }}
                  className="text-red-400 hover:text-red-300 text-sm px-3 py-1 border border-red-600/50 rounded hover:bg-red-600/20"
                >
                  Delete
                </button>
                <button
                  onClick={() => setSelectedImg(null)}
                  className="text-gray-400 hover:text-white text-xl px-2"
                >
                  ✕
                </button>
              </div>
            </div>
            <img
              src={api.getScreenshotUrl(selectedImg.id)}
              alt={`${selectedImg.package} ${selectedImg.version}`}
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