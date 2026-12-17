import { useEffect, useState } from "react";

import { getConfig, resetChat } from "./api.js";
import Chat from "./components/Chat.jsx";
import Panel from "./components/Panel.jsx";
import Wizard from "./components/Wizard.jsx";

function newId() {
  return globalThis.crypto?.randomUUID?.() ?? `s-${Math.random().toString(36).slice(2)}${Date.now()}`;
}

export default function App() {
  const [config, setConfig] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [mode, setMode] = useState("form"); // "form" or "chat"

  // Guided form state
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState({});

  // AI chat state (kept here so it survives switching between the two modes)
  const [sessionId] = useState(newId);
  const [messages, setMessages] = useState([]);
  const [chatProfile, setChatProfile] = useState({});

  useEffect(() => {
    getConfig().then(setConfig).catch((err) => setLoadError(err.message));
  }, []);

  async function handleChatReset() {
    await resetChat(sessionId).catch(() => {});
    setMessages([]);
    setChatProfile({});
  }

  if (loadError) return <p className="state">Could not load the app: {loadError}</p>;
  if (!config) return <p className="state">Loading...</p>;

  return (
    <div className="shell">
      <Panel
        config={config}
        mode={mode}
        step={step}
        onStep={(i) => { setMode("form"); setStep(i); }}
        profile={mode === "form" ? answers : chatProfile}
      />
      <main className="main">
        <div className="content">
          <div className="bar">
            <div className="mode">
              <button type="button" className={mode === "form" ? "on" : ""} onClick={() => setMode("form")}>
                Guided form
              </button>
              <button type="button" className={mode === "chat" ? "on" : ""} onClick={() => setMode("chat")}>
                AI chat
              </button>
            </div>
          </div>

          {mode === "form" ? (
            <Wizard config={config} step={step} setStep={setStep} answers={answers} setAnswers={setAnswers} />
          ) : (
            <Chat
              sessionId={sessionId}
              messages={messages}
              setMessages={setMessages}
              setProfile={setChatProfile}
              onReset={handleChatReset}
            />
          )}

          <p className="fine">
            This demo uses a free AI tier. Please do not enter personal data such as Aadhaar or phone numbers.
          </p>
        </div>
      </main>
    </div>
  );
}