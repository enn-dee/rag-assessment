import { useState } from "react";
import { sendChat } from "../api.js";

export default function Chat() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function submit(e) {
    e.preventDefault();
    if (!question.trim() || loading) return;
    const q = question.trim();
    setQuestion("");
    setError(null);
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setLoading(true);
    try {
      const r = await sendChat(q);
      setMessages((prev) => [...prev, { role: "assistant", data: r }]);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="chat">
      <div className="messages">
        {messages.map((m, i) => (
          <Message key={i} message={m} />
        ))}
        {loading && <div className="message assistant loading">Thinking…</div>}
        {error && <div className="message error">{error}</div>}
      </div>
      <form onSubmit={submit} className="composer">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about leave, VPN, reimbursements…"
          disabled={loading}
        />
        <button type="submit" disabled={loading || !question.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}

function Message({ message }) {
  if (message.role === "user") {
    return <div className="message user">{message.text}</div>;
  }
  const d = message.data;
  return (
    <div className="message assistant">
      <div className="answer">{d.answer}</div>
      <div className="meta">
        <span className={`badge badge-${d.confidence}`}>{d.confidence}</span>
        {d.blocked_action && (
          <span className="badge badge-blocked">blocked</span>
        )}
        {d.ticket_raised && (
          <span className="badge badge-ticket">ticket #{d.ticket_id}</span>
        )}
      </div>
      {d.confidence_reason && (
        <div className="reason">{d.confidence_reason}</div>
      )}
      {d.sources.length > 0 && (
        <div className="sources">
          <strong>Sources:</strong>
          <ul>
            {d.sources.map((s, i) => (
              <li key={i}>
                <code>{s.file}</code> — {s.section}
                {s.trust === "unofficial" && (
                  <span className="badge badge-unofficial">unofficial</span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
