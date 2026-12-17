async function request(path, options = {}) {
  const response = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

export const getConfig = () => request("/form-config");

export const matchSchemes = (profile) =>
  request("/match", { method: "POST", body: JSON.stringify({ profile }) });

export const sendChat = (sessionId, message) =>
  request("/chat", { method: "POST", body: JSON.stringify({ session_id: sessionId, message }) });

export const resetChat = (sessionId) => request(`/chat/${sessionId}`, { method: "DELETE" });