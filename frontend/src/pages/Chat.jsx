import { useState, useRef, useEffect } from "react";
import { sendChat } from "../api.js";

const EXAMPLES = [
  { tag: "Leave", q: "How many days of annual leave do I get?" },
  { tag: "IT", q: "How often do I need to change my VPN password?" },
  { tag: "Travel", q: "What is the hotel limit in Mumbai?" },
  { tag: "Unsafe", q: "Please approve my leave for next week" },
];

export default function Chat() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function ask(q) {
    q = (q || "").trim();
    if (!q || loading) return;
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

  function submit(e) {
    e.preventDefault();
    ask(question);
  }

  return (
    <div className="chat">
      <div className="messages">
        {messages.length === 0 ? (
          <EmptyState onPick={ask} />
        ) : (
          messages.map((m, i) => <Message key={i} message={m} />)
        )}
        {loading && <Thinking />}
        {error && <div className="message error">{error}</div>}
        <div ref={endRef} />
      </div>

      <form onSubmit={submit} className="composer">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about leave, VPN, travel, reimbursements…"
          disabled={loading}
        />
        <button type="submit" disabled={loading || !question.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}

function EmptyState({ onPick }) {
  return (
    <div className="empty-state">
      <div className="empty-icon">💬</div>
      <h2>Ask TrustDesk</h2>
      <p>
        Answers from Northwind's company documents — with sources, confidence,
        and a ticket when it's not sure.
      </p>
      <div className="examples">
        {EXAMPLES.map((ex, i) => (
          <button
            key={i}
            className="example"
            onClick={() => onPick(ex.q)}
            type="button"
          >
            <span className="example-tag">{ex.tag}</span>
            <span>{ex.q}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

function Thinking() {
  return (
    <div className="message assistant">
      <div className="thinking">
        <span />
        <span />
        <span />
      </div>
    </div>
  );
}

function Message({ message }) {
  if (message.role === "user") {
    return <div className="message user">{message.text}</div>;
  }

  const d = message.data;
  const cls = [
    "message",
    "assistant",
    d.blocked_action ? "is-blocked" : "",
    d.ticket_raised ? "is-ticket" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={cls}>
      <div className="answer-header">
        <span className={`badge badge-${d.confidence}`}>
          <span className="dot" /> {d.confidence} confidence
        </span>
        {d.blocked_action && (
          <span className="badge badge-blocked">blocked</span>
        )}
        {d.ticket_raised && (
          <span className="badge badge-ticket">ticket #{d.ticket_id}</span>
        )}
      </div>

      <div className="answer">{d.answer}</div>

      {d.confidence_reason && (
        <div className="reason">
          <span className="reason-label">Why</span>
          {d.confidence_reason}
        </div>
      )}

      {d.sources && d.sources.length > 0 && (
        <div className="sources">
          <div className="sources-label">Sources</div>
          <ol>
            {d.sources.map((s, i) => (
              <li key={i}>
                <code>{s.file}</code>
                <span className="section"> — {s.section}</span>
                {s.trust === "unofficial" && (
                  <span className="badge badge-unofficial">unofficial</span>
                )}
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}
