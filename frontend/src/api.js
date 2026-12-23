const API_BASE = "http://localhost:8000";

export async function sendChat(question) {
  const r = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  if (!r.ok) {
    const err = await r.json().catch(() => ({}));
    throw new Error(err.detail || `HTTP ${r.status}`);
  }
  return r.json();
}

export async function listTickets(adminKey, onlyOpen = false) {
  const r = await fetch(`${API_BASE}/tickets?only_open=${onlyOpen}`, {
    headers: { "X-Admin-Key": adminKey },
  });
  if (r.status === 401) throw new Error("Unauthorized");
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

export async function resolveTicket(adminKey, id) {
  const r = await fetch(`${API_BASE}/tickets/${id}/resolve`, {
    method: "POST",
    headers: { "X-Admin-Key": adminKey },
  });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}
