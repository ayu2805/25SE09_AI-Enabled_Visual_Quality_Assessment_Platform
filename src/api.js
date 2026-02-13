const API_URL = "http://localhost:8000";

async function request(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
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

  deleteRecording: (id) =>
    request(`${API_URL}/recordings/${id}`, { method: "DELETE" }),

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

  deleteReport: (id) =>
    request(`${API_URL}/reports/${id}`, { method: "DELETE" }),

  getArtifactUrl: (id) => `${API_URL}/artifacts/${id}`,

  getScreenshots: () =>
    request(`${API_URL}/screenshots`),

  getScreenshotUrl: (id) => `${API_URL}/screenshots/${id}`,

  deleteScreenshot: (id) =>
    request(`${API_URL}/screenshots/${id}`, { method: "DELETE" }),

  deleteScreenshotsBulk: (pkg, version) => {
    const params = new URLSearchParams();
    if (pkg) params.append("package", pkg);
    if (version) params.append("version", version);
    const qs = params.toString();
    return request(`${API_URL}/screenshots${qs ? `?${qs}` : ""}`, {
      method: "DELETE",
    });
  },

  getAvailableData: () =>
    request(`${API_URL}/available-data`),

  getScreenshotCount: (pkg, version) =>
    request(`${API_URL}/screenshot-count?package=${encodeURIComponent(pkg)}&version=${encodeURIComponent(version)}`),

  getReportLabels: (reportId) =>
    request(`${API_URL}/reports/${reportId}/labels`),

  saveReportLabels: (reportId, labels) =>
    request(`${API_URL}/reports/${reportId}/labels`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ labels }),
    }),

  getReportLabels: (reportId) =>
    request(`${API_URL}/reports/${reportId}/labels`),

  saveReportLabels: (reportId, labels) =>
    request(`${API_URL}/reports/${reportId}/labels`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ labels }),
    }),
};