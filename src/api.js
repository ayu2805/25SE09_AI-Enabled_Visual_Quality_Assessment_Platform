const API_URL = "http://localhost:8000";

async function request(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export const api = {
  startRecord: (name) =>
    request(`${API_URL}/record/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    }),

  stopRecord: () =>
    request(`${API_URL}/record/stop`, { method: "POST" }),

  startReplay: (name) =>
    request(`${API_URL}/replay/${name}`, { method: "POST" }),

  getRecordings: () =>
    request(`${API_URL}/recordings`),

  startMonitor: (packageName, activity) =>
    request(`${API_URL}/monitor/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ package: packageName, activity }),
    }),

  stopMonitor: () =>
    request(`${API_URL}/monitor/stop`, { method: "POST" }),

  startCompare: (pkg, v1, v2) =>
    request(`${API_URL}/compare`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ package: pkg, v1, v2 }),
    }),

  getReports: () =>
    request(`${API_URL}/reports`),

  getReportDetail: (id) =>
    request(`${API_URL}/reports/${id}`),

  getArtifactUrl: (id) => `${API_URL}/artifacts/${id}`,
};