import React, { useEffect, useState } from "react";
import { X, CheckCircle2, AlertCircle, Trash2, PlugZap } from "lucide-react";

export default function SettingsModal({
  isOpen,
  onClose,
  theme,
  onToggleTheme,
  settings,
  onSaveSettings,
  onTestConnection,
  onClearHistory,
  health,
}) {
  const [draft, setDraft] = useState({
    model: settings.model || "default-model",
    temperature: settings.temperature ?? 0.7,
    maxTokens: settings.maxTokens ?? 1024,
    chatMode: settings.chatMode || "live",
    baseUrl: settings.baseUrl || "https://api.example.com/v1",
    apiKey: "",
  });
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);
  const [feedback, setFeedback] = useState(null);

  useEffect(() => {
    if (isOpen) {
      setDraft({
        model: settings.model || "default-model",
        temperature: settings.temperature ?? 0.7,
        maxTokens: settings.maxTokens ?? 1024,
        chatMode: settings.chatMode || "live",
        baseUrl: settings.baseUrl || "https://api.example.com/v1",
        apiKey: "",
      });
      setConfirmClear(false);
      setFeedback(null);
    }
  }, [isOpen, settings]);

  if (!isOpen) return null;

  const handleSave = async () => {
    setSaving(true);
    setFeedback(null);
    try {
      await onSaveSettings({
        model: draft.model,
        temperature: draft.temperature,
        max_tokens: draft.maxTokens,
        theme,
        chat_mode: draft.chatMode,
        brain_api_base_url: draft.baseUrl,
        ...(draft.apiKey.trim() ? { brain_api_key: draft.apiKey.trim() } : {}),
      });
      setDraft((prev) => ({ ...prev, apiKey: "" }));
      setFeedback({ ok: true, text: "Settings saved locally." });
    } catch (err) {
      setFeedback({ ok: false, text: err.message || "Failed to save settings." });
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async () => {
    setTesting(true);
    setFeedback(null);
    try {
      const result = await onTestConnection();
      setFeedback({ ok: result.ok, text: result.message });
    } catch (err) {
      setFeedback({ ok: false, text: err.message || "Connection test failed." });
    } finally {
      setTesting(false);
    }
  };

  const handleClear = async () => {
    if (!confirmClear) {
      setConfirmClear(true);
      return;
    }
    try {
      const res = await onClearHistory();
      setConfirmClear(false);
      setFeedback({
        ok: true,
        text: `Cleared ${res.cleared_count} saved conversation(s).`,
      });
    } catch (err) {
      setFeedback({ ok: false, text: err.message || "Failed to clear history." });
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="settings-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <h2 id="settings-title">Kishore Settings</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Close">
            <X size={18} />
          </button>
        </div>

        <div className="modal-body">
          <div className="setting-group">
            <label>Backend Status</label>
            <div className="status-pill-row">
              {health ? (
                <span className="status-pill ok">
                  <CheckCircle2 size={14} />
                  Connected ({health.phase})
                </span>
              ) : (
                <span className="status-pill warn">
                  <AlertCircle size={14} />
                  Backend unreachable
                </span>
              )}
            </div>
          </div>

          <div className="setting-group">
            <label>Appearance</label>
            <div className="theme-toggle-row">
              <button
                className={`choice-btn ${theme === "dark" ? "active" : ""}`}
                onClick={() => theme !== "dark" && onToggleTheme()}
              >
                Dark
              </button>
              <button
                className={`choice-btn ${theme === "light" ? "active" : ""}`}
                onClick={() => theme !== "light" && onToggleTheme()}
              >
                Light
              </button>
            </div>
          </div>

          <div className="setting-group">
            <label>Chat Mode</label>
            <div className="theme-toggle-row">
              <button
                className={`choice-btn ${draft.chatMode === "live" ? "active" : ""}`}
                onClick={() => setDraft({ ...draft, chatMode: "live" })}
              >
                Live Brain API
              </button>
              <button
                className={`choice-btn ${draft.chatMode === "mock" ? "active" : ""}`}
                onClick={() => setDraft({ ...draft, chatMode: "mock" })}
              >
                Mock Preview
              </button>
            </div>
          </div>

          <div className="setting-group">
            <label htmlFor="api-key-input">
              Brain API Key{" "}
              <span className="muted-inline">
                {settings.maskedApiKey
                  ? `(Saved: ${settings.maskedApiKey})`
                  : "(Not configured)"}
              </span>
            </label>
            <input
              id="api-key-input"
              type="password"
              value={draft.apiKey}
              onChange={(e) => setDraft({ ...draft, apiKey: e.target.value })}
              placeholder="Paste new API key to save to local .env"
              autoComplete="off"
            />
          </div>

          <div className="setting-group">
            <label htmlFor="base-url-input">Brain API Base URL</label>
            <input
              id="base-url-input"
              type="text"
              value={draft.baseUrl}
              onChange={(e) => setDraft({ ...draft, baseUrl: e.target.value })}
            />
          </div>

          <div className="setting-group">
            <label htmlFor="model-input">Model</label>
            <input
              id="model-input"
              type="text"
              value={draft.model}
              onChange={(e) => setDraft({ ...draft, model: e.target.value })}
            />
          </div>

          <div className="setting-group">
            <label htmlFor="temp-range">
              Temperature: <strong>{draft.temperature}</strong>
            </label>
            <input
              id="temp-range"
              type="range"
              min="0"
              max="2"
              step="0.1"
              value={draft.temperature}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  temperature: parseFloat(e.target.value),
                })
              }
            />
          </div>

          <div className="setting-group">
            <label htmlFor="tokens-input">Max Response Tokens</label>
            <input
              id="tokens-input"
              type="number"
              min="64"
              max="32768"
              step="64"
              value={draft.maxTokens}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  maxTokens: parseInt(e.target.value || "1024", 10),
                })
              }
            />
          </div>

          {feedback && (
            <div className={`status-pill ${feedback.ok ? "ok" : "warn"}`}>
              {feedback.ok ? <CheckCircle2 size={14} /> : <AlertCircle size={14} />}
              <span>{feedback.text}</span>
            </div>
          )}

          <div className="modal-utility-row">
            <button
              className="btn-secondary"
              onClick={handleTest}
              disabled={testing}
            >
              <PlugZap size={14} />
              <span>{testing ? "Testing..." : "Test Connection"}</span>
            </button>
            <button className="btn-danger" onClick={handleClear}>
              <Trash2 size={14} />
              <span>{confirmClear ? "Confirm Clear All" : "Clear History"}</span>
            </button>
          </div>

          <p className="setting-note">
            API keys are stored only in your local backend `.env` file and are
            never sent back to the browser.
          </p>
        </div>

        <div className="modal-footer">
          <button className="btn-secondary" onClick={onClose}>
            Close
          </button>
          <button className="btn-primary" onClick={handleSave} disabled={saving}>
            {saving ? "Saving..." : "Save Settings"}
          </button>
        </div>
      </div>
    </div>
  );
}
