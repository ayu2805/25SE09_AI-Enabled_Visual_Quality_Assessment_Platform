const API_URL = "http://localhost:8000";

export const api = {
  startRecord: async (name) => {
    const res = await fetch(`${API_URL}/record/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    });
    return res.json();
  },

  stopRecord: async () => {
    const res = await fetch(`${API_URL}/record/stop`, { method: "POST" });
    return res.json();
  },

  startReplay: async (name) => {
    const res = await fetch(`${API_URL}/replay/${name}`, { method: "POST" });
    return res.json();
  },

  startMonitor: async (package_name, activity) => {
    const res = await fetch(`${API_URL}/monitor/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ package: package_name, activity }),
    });
    return res.json();
  },

  stopMonitor: async () => {
    const res = await fetch(`${API_URL}/monitor/stop`, { method: "POST" });
    return res.json();
  },

  startCompare: async (pkg, v1, v2) => {
    const res = await fetch(`${API_URL}/compare`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ package: pkg, v1, v2 }),
    });
    return res.json();
  },

  getReports: async () => {
    const res = await fetch(`${API_URL}/reports`);
    return res.json();
  },

  getReportDetail: async (id) => {
    const res = await fetch(`${API_URL}/reports/${id}`);
    return res.json();
  },
  
  getArtifactUrl: (id) => `${API_URL}/artifacts/${id}`
};