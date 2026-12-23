import React, { useRef } from "react";
import { SendHorizontal, Square } from "lucide-react";

export default function ChatInput({
  value,
  onChange,
  onSend,
  onStop,
  isStreaming,
  disabled,
  modeLabel,
}) {
  const textareaRef = useRef(null);

  const handleInput = (e) => {
    onChange(e.target.value);
    const el = textareaRef.current;
    if (el) {
      el.style.height = "auto";
      el.style.height = `${Math.min(el.scrollHeight, 180)}px`;
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (!isStreaming && value.trim()) {
        onSend();
        if (textareaRef.current) {
          textareaRef.current.style.height = "auto";
        }
      }
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (isStreaming) {
      onStop();
      return;
    }
    if (value.trim()) {
      onSend();
      if (textareaRef.current) {
        textareaRef.current.style.height = "auto";
      }
    }
  };

  return (
    <form className="composer-wrapper" onSubmit={handleSubmit}>
      <div className="composer-box">
        <textarea
          ref={textareaRef}
          rows={1}
          value={value}
          onChange={handleInput}
          onKeyDown={handleKeyDown}
          placeholder="Message Kishore... (Enter to send, Shift+Enter for new line)"
          disabled={disabled}
          aria-label="Message input"
        />

        {isStreaming ? (
          <button
            type="submit"
            className="send-btn stop"
            title="Stop generation"
            aria-label="Stop generation"
          >
            <Square size={15} />
          </button>
        ) : (
          <button
            type="submit"
            className="send-btn"
            disabled={!value.trim() || disabled}
            title="Send message"
            aria-label="Send message"
          >
            <SendHorizontal size={16} />
          </button>
        )}
      </div>
      <p className="composer-hint">
        {modeLabel ||
          "All requests stay on your local backend — API keys are never exposed in the browser."}
      </p>
    </form>
  );
}
