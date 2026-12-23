/**
 * Local backend API helpers for Kishore.
 * All requests go to the local FastAPI server — API keys never enter the browser.
 */

async function parseJsonOrThrow(response) {
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const err = await response.json();
      if (err.detail) detail = err.detail;
    } catch {
      // Ignore JSON parse error
    }
    throw new Error(detail);
  }
  return response.json();
}

export async function checkHealth() {
  const response = await fetch("/api/health");
  return parseJsonOrThrow(response);
}

export async function fetchConversations(query = "") {
  const params = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : "";
  const response = await fetch(`/api/conversations${params}`);
  return parseJsonOrThrow(response);
}

export async function createConversation(title = "New Chat") {
  const response = await fetch("/api/conversations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  return parseJsonOrThrow(response);
}

export async function fetchConversation(conversationId) {
  const response = await fetch(`/api/conversations/${conversationId}`);
  return parseJsonOrThrow(response);
}

export async function renameConversation(conversationId, title) {
  const response = await fetch(`/api/conversations/${conversationId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  return parseJsonOrThrow(response);
}

export async function deleteConversation(conversationId) {
  const response = await fetch(`/api/conversations/${conversationId}`, {
    method: "DELETE",
  });
  return parseJsonOrThrow(response);
}

export async function clearAllConversations() {
  const response = await fetch("/api/conversations", {
    method: "DELETE",
  });
  return parseJsonOrThrow(response);
}

export async function fetchSettings() {
  const response = await fetch("/api/settings");
  return parseJsonOrThrow(response);
}

export async function saveSettings(payload) {
  const response = await fetch("/api/settings", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow(response);
}

export async function testConnection() {
  const response = await fetch("/api/connection/test", {
    method: "POST",
  });
  return parseJsonOrThrow(response);
}

export async function streamChat({
  messages,
  conversationId,
  regenerate = false,
  model,
  temperature,
  maxTokens,
  signal,
  onDelta,
}) {
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      messages: messages.map(({ role, content }) => ({ role, content })),
      conversation_id: conversationId || null,
      regenerate,
      model,
      temperature,
      max_tokens: maxTokens,
      stream: true,
    }),
    signal,
  });

  if (!response.ok) {
    await parseJsonOrThrow(response);
  }

  const reader = response.body?.getReader();
  if (!reader) {
    throw new Error("Streaming is not supported by this browser.");
  }

  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() || "";

    for (const event of events) {
      const line = event
        .split("\n")
        .find((l) => l.startsWith("data: "));
      if (!line) continue;

      const data = JSON.parse(line.slice(6));
      if (data.error) {
        throw new Error(data.error);
      }
      if (data.delta) {
        onDelta(data.delta);
      }
    }
  }
}
