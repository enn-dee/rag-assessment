import { useState } from "react";
import { listTickets, resolveTicket } from "../api.js";

const KEY_STORAGE = "trustdesk_admin_key";

export default function Admin() {
  const [key, setKey] = useState(() => localStorage.getItem(KEY_STORAGE) || "");
  const [authed, setAuthed] = useState(false);
  const [tickets, setTickets] = useState([]);
  const [onlyOpen, setOnlyOpen] = useState(false);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function load(openOnly = onlyOpen) {
    setLoading(true);
    setError(null);
    try {
      const t = await listTickets(key, openOnly);
      setTickets(t);
      setAuthed(true);
    } catch (e) {
      setError(e.message);
      setAuthed(false);
    } finally {
      setLoading(false);
    }
  }

  function login(e) {
    e.preventDefault();
    localStorage.setItem(KEY_STORAGE, key);
    load();
  }

  function toggleOpen(checked) {
    setOnlyOpen(checked);
    load(checked);
  }

  async function onResolve(id) {
    try {
      await resolveTicket(key, id);
      await load();
    } catch (e) {
      setError(e.message);
    }
  }

  function logout() {
    localStorage.removeItem(KEY_STORAGE);
    setKey("");
    setAuthed(false);
    setTickets([]);
  }

  if (!authed) {
    return (
      <div className="admin login">
        <h2>Admin login</h2>
        <p>Enter the admin key to view and resolve tickets.</p>
        <form onSubmit={login}>
          <input
            type="password"
            value={key}
            onChange={(e) => setKey(e.target.value)}
            placeholder="Admin key"
            autoFocus
          />
          <button type="submit">Log in</button>
        </form>
        {error && <div className="error">{error}</div>}
      </div>
    );
  }

  const openCount = tickets.filter((t) => !t.resolved).length;
  const resolvedCount = tickets.length - openCount;

  return (
    <div className="admin">
      <div className="admin-header">
        <h2>Tickets</h2>
        <div className="admin-actions">
          <label>
            <input
              type="checkbox"
              checked={onlyOpen}
              onChange={(e) => toggleOpen(e.target.checked)}
            />
            Only open
          </label>
          <button onClick={() => load()} disabled={loading} className="ghost">
            {loading ? "Loading…" : "Refresh"}
          </button>
          <button onClick={logout} className="ghost">
            Log out
          </button>
        </div>
      </div>

      <div className="stats">
        <div className="stat open">
          <div className="stat-label">Open</div>
          <div className="stat-value">{openCount}</div>
        </div>
        <div className="stat">
          <div className="stat-label">Resolved</div>
          <div className="stat-value">{resolvedCount}</div>
        </div>
        <div className="stat">
          <div className="stat-label">Total</div>
          <div className="stat-value">{tickets.length}</div>
        </div>
      </div>

      {error && <div className="error">{error}</div>}

      {tickets.length === 0 ? (
        <div className="admin-empty">
          {onlyOpen ? "No open tickets. 🎉" : "No tickets yet."}
        </div>
      ) : (
        <table className="tickets-table">
          <thead>
            <tr>
              <th>#</th>
              <th>Question</th>
              <th>Confidence</th>
              <th>Created</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {tickets.map((t) => (
              <tr key={t.id} className={t.resolved ? "resolved" : ""}>
                <td className="id">{t.id}</td>
                <td className="question-cell">{t.question}</td>
                <td>
                  <span className={`badge badge-${t.confidence}`}>
                    <span className="dot" /> {t.confidence}
                  </span>
                </td>
                <td>{new Date(t.created_at).toLocaleString()}</td>
                <td>
                  {t.resolved ? (
                    <span className="resolved-tag">✓ Resolved</span>
                  ) : (
                    <button onClick={() => onResolve(t.id)}>
                      Mark resolved
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
