import React, { useCallback, useEffect, useRef, useState } from "react";
import { PanelLeftOpen, AlertTriangle, X, Sparkles } from "lucide-react";
import Sidebar from "./components/Sidebar";
import ChatArea from "./components/ChatArea";
import ChatInput from "./components/ChatInput";
import SettingsModal from "./components/SettingsModal";
import {
  checkHealth,
  clearAllConversations,
  createConversation,
  deleteConversation,
  fetchConversation,
  fetchConversations,
  fetchSettings,
  renameConversation,
  saveSettings,
  streamChat,
  testConnection,
} from "./api/chatClient";

const makeId = () =>
  typeof crypto !== "undefined" && crypto.randomUUID
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;

const mapMessages = (rows = []) =>
  rows.map((m) => ({
    id: m.id,
    role: m.role,
    content: m.content,
    timestamp: m.created_at || m.timestamp,
  }));

export default function App() {
  const [theme, setTheme] = useState(
    () => localStorage.getItem("kishore_theme") || "dark"
  );
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [conversations, setConversations] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [activeMessages, setActiveMessages] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [errorBanner, setErrorBanner] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [health, setHealth] = useState(null);
  const [settings, setSettings] = useState({
    model: "default-model",
    temperature: 0.7,
    maxTokens: 1024,
    chatMode: "live",
    baseUrl: "https://api.example.com/v1",
    maskedApiKey: "",
    apiConfigured: false,
  });

  const abortControllerRef = useRef(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("kishore_theme", theme);
  }, [theme]);

  const refreshConversations = useCallback(async (query = "") => {
    try {
      const list = await fetchConversations(query);
      setConversations(list);
      return list;
    } catch {
      return [];
    }
  }, []);

  const loadConversationMessages = useCallback(async (id) => {
    if (!id) {
      setActiveMessages([]);
      return;
    }
    try {
      const detail = await fetchConversation(id);
      setActiveMessages(mapMessages(detail.messages));
    } catch (err) {
      setErrorBanner(err.message || "Failed to load conversation.");
    }
  }, []);

  const applySettingsSnapshot = useCallback((data) => {
    setSettings({
      model: data.model,
      temperature: data.temperature,
      maxTokens: data.max_tokens,
      chatMode: data.chat_mode,
      baseUrl: data.brain_api_base_url,
      maskedApiKey: data.masked_api_key || "",
      apiConfigured: data.api_configured,
    });
    if (data.theme === "dark" || data.theme === "light") {
      setTheme(data.theme);
    }
  }, []);

  useEffect(() => {
    checkHealth()
      .then((data) => {
        setHealth(data);
      })
      .catch(() => {
        setHealth(null);
        setErrorBanner(
          "Cannot reach the local Kishore backend. Make sure FastAPI is running on port 8000."
        );
      });

    fetchSettings()
      .then(applySettingsSnapshot)
      .catch(() => {});

    refreshConversations().then((list) => {
      if (list.length > 0) {
        setActiveId(list[0].id);
        loadConversationMessages(list[0].id);
      }
    });
  }, [refreshConversations, loadConversationMessages, applySettingsSnapshot]);

  useEffect(() => {
    const timer = setTimeout(() => {
      refreshConversations(searchQuery);
    }, 180);
    return () => clearTimeout(timer);
  }, [searchQuery, refreshConversations]);

  const handleSelectConversation = async (id) => {
    if (isStreaming) handleStop();
    setActiveId(id);
    setErrorBanner("");
    await loadConversationMessages(id);
  };

  const handleNewChat = async () => {
    if (isStreaming) handleStop();
    setErrorBanner("");
    try {
      const created = await createConversation("New Chat");
      setConversations((prev) => [created, ...prev]);
      setActiveId(created.id);
      setActiveMessages([]);
    } catch (err) {
      setErrorBanner(err.message || "Could not create a new chat.");
    }
  };

  const handleRename = async (id, title) => {
    try {
      const updated = await renameConversation(id, title);
      setConversations((prev) =>
        prev.map((c) => (c.id === id ? updated : c))
      );
    } catch (err) {
      setErrorBanner(err.message || "Could not rename conversation.");
    }
  };

  const handleDelete = async (id) => {
    if (id === activeId && isStreaming) handleStop();
    try {
      await deleteConversation(id);
      const list = await refreshConversations(searchQuery);
      if (id === activeId) {
        if (list.length > 0) {
          setActiveId(list[0].id);
          await loadConversationMessages(list[0].id);
        } else {
          setActiveId(null);
          setActiveMessages([]);
        }
      }
    } catch (err) {
      setErrorBanner(err.message || "Could not delete conversation.");
    }
  };

  const runAssistantStream = async (
    convId,
    historyMessages,
    regenerate = false
  ) => {
    const assistantMsgId = makeId();
    const placeholder = {
      id: assistantMsgId,
      role: "assistant",
      content: "",
      timestamp: new Date().toISOString(),
    };

    setActiveMessages([...historyMessages, placeholder]);

    const controller = new AbortController();
    abortControllerRef.current = controller;
    setIsStreaming(true);
    setErrorBanner("");

    try {
      await streamChat({
        messages: historyMessages,
        conversationId: convId,
        regenerate,
        model: settings.model,
        temperature: settings.temperature,
        maxTokens: settings.maxTokens,
        signal: controller.signal,
        onDelta: (delta) => {
          setActiveMessages((prev) =>
            prev.map((m) =>
              m.id === assistantMsgId
                ? { ...m, content: m.content + delta }
                : m
            )
          );
        },
      });
      await refreshConversations(searchQuery);
    } catch (err) {
      if (err.name !== "AbortError") {
        setErrorBanner(err.message || "Failed to get a response.");
        setActiveMessages((prev) =>
          prev.filter((m) => m.id !== assistantMsgId)
        );
      }
    } finally {
      abortControllerRef.current = null;
      setIsStreaming(false);
    }
  };

  const handleSend = async (overrideText) => {
    const text = (overrideText ?? input).trim();
    if (!text || isStreaming) return;

    let targetId = activeId;
    if (!targetId) {
      try {
        const created = await createConversation("New Chat");
        targetId = created.id;
        setActiveId(targetId);
        setConversations((prev) => [created, ...prev]);
      } catch (err) {
        setErrorBanner(err.message || "Could not start conversation.");
        return;
      }
    }

    const userMsg = {
      id: makeId(),
      role: "user",
      content: text,
      timestamp: new Date().toISOString(),
    };

    const nextHistory = [...activeMessages, userMsg];
    if (!overrideText) setInput("");

    await runAssistantStream(targetId, nextHistory, false);
  };

  const handleStop = () => {
    abortControllerRef.current?.abort();
  };

  const handleRegenerate = async () => {
    if (isStreaming || !activeId) return;
    const msgs = [...activeMessages];
    if (msgs.length === 0) return;
    if (msgs[msgs.length - 1].role === "assistant") {
      msgs.pop();
    }
    if (msgs.length === 0) return;
    await runAssistantStream(activeId, msgs, true);
  };

  const handleSaveSettings = async (payload) => {
    const updated = await saveSettings(payload);
    applySettingsSnapshot(updated);
    const nextHealth = await checkHealth().catch(() => null);
    if (nextHealth) setHealth(nextHealth);
  };

  const handleToggleTheme = () => {
    const nextTheme = theme === "dark" ? "light" : "dark";
    setTheme(nextTheme);
    saveSettings({ theme: nextTheme }).catch(() => {});
  };

  const handleClearHistory = async () => {
    if (isStreaming) handleStop();
    const res = await clearAllConversations();
    setConversations([]);
    setActiveId(null);
    setActiveMessages([]);
    return res;
  };

  return (
    <div className="app-shell">
      <Sidebar
        isOpen={sidebarOpen}
        onToggle={() => setSidebarOpen((o) => !o)}
        conversations={conversations}
        activeId={activeId}
        onSelect={handleSelectConversation}
        onNewChat={handleNewChat}
        onRename={handleRename}
        onDelete={handleDelete}
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        theme={theme}
        onToggleTheme={handleToggleTheme}
        onOpenSettings={() => setSettingsOpen(true)}
      />

      <main className="workspace">
        <header className="topbar">
          <div className="topbar-left">
            {!sidebarOpen && (
              <button
                className="icon-btn"
                onClick={() => setSidebarOpen(true)}
                aria-label="Open sidebar"
                title="Open sidebar"
              >
                <PanelLeftOpen size={18} />
              </button>
            )}
            <div className="brand">
              <Sparkles size={16} className="brand-icon" />
              <span className="brand-name">Kishore</span>
              <span className="phase-badge">
                {health
                  ? health.chat_mode === "mock"
                    ? "Mock Preview"
                    : health.api_configured
                      ? "Brain Live"
                      : "Needs .env Config"
                  : "Offline"}
              </span>
            </div>
          </div>
          <div className="topbar-right">
            <span
              className={`conn-dot ${health ? "online" : "offline"}`}
              title={health ? "Backend connected" : "Backend offline"}
            />
          </div>
        </header>

        {errorBanner && (
          <div className="error-banner" role="alert">
            <AlertTriangle size={16} />
            <span>{errorBanner}</span>
            <button
              className="icon-btn-sm"
              onClick={() => setErrorBanner("")}
              aria-label="Dismiss error"
            >
              <X size={14} />
            </button>
          </div>
        )}

        <ChatArea
          messages={activeMessages}
          isStreaming={isStreaming}
          onRegenerate={handleRegenerate}
          onPickPrompt={(prompt) => handleSend(prompt)}
        />

        <ChatInput
          value={input}
          onChange={setInput}
          onSend={() => handleSend()}
          onStop={handleStop}
          isStreaming={isStreaming}
          disabled={false}
          modeLabel={
            health
              ? health.chat_mode === "mock"
                ? "Mock preview mode active — chats are saved locally in SQLite."
                : health.api_configured
                  ? `Connected to Brain API (model: ${settings.model}) — chats saved locally.`
                  : "Brain API not configured yet — copy .env.example to .env and configure your provider."
              : "Connecting to local Kishore backend..."
          }
        />
      </main>

      <SettingsModal
        isOpen={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        theme={theme}
        onToggleTheme={handleToggleTheme}
        settings={settings}
        onSaveSettings={handleSaveSettings}
        onTestConnection={testConnection}
        onClearHistory={handleClearHistory}
        health={health}
      />
    </div>
  );
}
