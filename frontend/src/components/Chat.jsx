import { useEffect, useRef, useState } from "react";

import { sendChat } from "../api.js";

export default function Chat({ sessionId, messages, setMessages, setProfile, onReset }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  async function handleSubmit(event) {
    event.preventDefault();
    const message = text.trim();
    if (!message || busy) return;

    setText("");
    setError("");
    setBusy(true);
    setMessages((prev) => [...prev, { role: "user", content: message }]);

    try {
      const data = await sendChat(sessionId, message);
      setMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
      setProfile(data.profile);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <div className="eyebrow">AI chat</div>
      <h1 className="title">Tell me about yourself</h1>
      <p className="sub">Write in Hindi, Hinglish or English. I will ask only what is needed.</p>

      <div className="messages" aria-live="polite">
        {messages.length === 0 && (
          <p className="hint">Try: "main 24 saal ka kisan hoon, Bihar se, income tax nahi bharta"</p>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role}`}>
            {m.content}
          </div>
        ))}
        {busy && <div className="bubble assistant muted">Thinking...</div>}
        {error && <p className="error">{error}</p>}
        <div ref={endRef} />
      </div>

      <form className="composer" onSubmit={handleSubmit}>
        <input
          className="input"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Type in Hindi, Hinglish or English"
          maxLength={1000}
        />
        <button type="submit" className="primary" disabled={busy || !text.trim()}>
          Send
        </button>
        {messages.length > 0 && (
          <button type="button" className="ghost" onClick={onReset}>
            Start over
          </button>
        )}
      </form>
    </section>
  );
}