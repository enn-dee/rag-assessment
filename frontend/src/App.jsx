import { useState } from "react";
import Chat from "./pages/Chat.jsx";
import Admin from "./pages/Admin.jsx";

export default function App() {
  const [page, setPage] = useState("chat");
  return (
    <div className="app">
      <header>
        <h1>TrustDesk</h1>
        <nav>
          <button
            type="button"
            className={page === "chat" ? "active" : ""}
            onClick={() => setPage("chat")}
          >
            Chat
          </button>
          <button
            type="button"
            className={page === "admin" ? "active" : ""}
            onClick={() => setPage("admin")}
          >
            Admin
          </button>
        </nav>
      </header>
      {page === "chat" ? <Chat /> : <Admin />}
    </div>
  );
}
