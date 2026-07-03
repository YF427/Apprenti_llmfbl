const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function api<T = any>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`${path}: ${res.status}`);
  return res.json();
}

export const getOverview = () => api("/metrics/overview");
export const getGaps = () => api("/curiosity/gaps");
export const getSelfReports = () => api("/learning/self-reports");
export const getDatasetStats = () => api("/learning/dataset/stats");
export const triggerCycle = () => api("/curiosity/cycle", { method: "POST" });
export const sendChat = (message: string, conversation_id?: string) =>
  api("/chat", { method: "POST", body: JSON.stringify({ message, conversation_id }) });
