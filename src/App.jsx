import { useState, useEffect } from 'react';
import { api } from './api';

function App() {
  const [activeTab, setActiveTab] = useState('record');
  const [status, setStatus] = useState('');

  return (
    <div className="flex h-screen bg-gray-900 text-gray-100 font-mono">
      <div className="w-64 bg-gray-800 p-4 border-r border-gray-700">
        <h1 className="text-xl font-bold mb-8 text-blue-400">AutoDroid</h1>
        <nav className="space-y-2">
          {['record', 'monitor', 'compare', 'reports'].map((tab) => (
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
        {activeTab === 'reports' && <ReportsPane />}
      </div>
    </div>
  );
}

function RecordPane({ setStatus }) {
  const [testName, setTestName] = useState('');
  
  const handleStart = async () => {
    if (!testName) return alert('Enter test name');
    setStatus(`Recording ${testName}...`);
    await api.startRecord(testName);
  };

  const handleStop = async () => {
    await api.stopRecord();
    setStatus('Recording saved.');
  };

  const handleReplay = async () => {
    if (!testName) return alert('Enter test name');
    setStatus(`Replaying ${testName}...`);
    await api.startReplay(testName);
  };

  return (
    <div className="max-w-md space-y-6">
      <h2 className="text-2xl font-bold">Record & Replay</h2>
      <div className="space-y-4 bg-gray-800 p-6 rounded-lg">
        <div>
          <label className="block text-sm mb-2">Test Name</label>
          <input 
            value={testName}
            onChange={(e) => setTestName(e.target.value)}
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 outline-none focus:border-blue-500"
            placeholder="e.g. login_flow_v1"
          />
        </div>
        <div className="flex gap-4">
          <button onClick={handleStart} className="flex-1 bg-green-600 hover:bg-green-500 py-2 rounded">
            Record
          </button>
          <button onClick={handleStop} className="flex-1 bg-red-600 hover:bg-red-500 py-2 rounded">
            Stop
          </button>
        </div>
        <button onClick={handleReplay} className="w-full bg-blue-600 hover:bg-blue-500 py-2 rounded">
          Replay Text
        </button>
      </div>
    </div>
  );
}

function MonitorPane({ setStatus }) {
  const [pkg, setPkg] = useState('');
  const [act, setAct] = useState('');

  const toggleMonitor = async (start) => {
    if (start) {
      if (!pkg || !act) return alert('Fill fields');
      setStatus(`Monitoring ${pkg}...`);
      await api.startMonitor(pkg, act);
    } else {
      await api.stopMonitor();
      setStatus('Monitoring stopped.');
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
          <button onClick={() => toggleMonitor(true)} className="flex-1 bg-green-600 py-2 rounded">Start</button>
          <button onClick={() => toggleMonitor(false)} className="flex-1 bg-red-600 py-2 rounded">Stop</button>
        </div>
      </div>
    </div>
  );
}

function ComparePane({ setStatus }) {
  const [form, setForm] = useState({ pkg: '', v1: '', v2: '' });

  const runCompare = async () => {
    setStatus('Comparison queued...');
    await api.startCompare(form.pkg, form.v1, form.v2);
  };

  return (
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
        <button onClick={runCompare} className="w-full bg-purple-600 hover:bg-purple-500 py-2 rounded">
          Run Analysis
        </button>
      </div>
    </div>
  );
}

function ReportsPane() {
  const [reports, setReports] = useState([]);
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    api.getReports().then(setReports);
  }, []);

  const loadDetail = async (id) => {
    const detail = await api.getReportDetail(id);
    setSelected(detail);
  };

  return (
    <div className="h-full flex gap-6">
      <div className="w-1/3 bg-gray-800 rounded-lg overflow-hidden flex flex-col">
        <div className="p-4 bg-gray-700 font-bold">History</div>
        <div className="flex-1 overflow-auto p-2 space-y-2">
          {reports.map(r => (
            <div 
              key={r.id} 
              onClick={() => loadDetail(r.id)}
              className="p-3 bg-gray-700/50 hover:bg-gray-600 cursor-pointer rounded border border-gray-600"
            >
              <div className="font-bold text-blue-300">{r.package}</div>
              <div className="text-sm">{r.v1} vs {r.v2}</div>
              <div className="text-xs text-gray-500">{new Date(r.date).toLocaleString()}</div>
            </div>
          ))}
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

export default App;