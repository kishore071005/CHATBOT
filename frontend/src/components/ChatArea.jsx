import React, { useEffect, useRef } from "react";
import { Sparkles } from "lucide-react";
import MessageBubble from "./MessageBubble";

const STARTER_PROMPTS = [
  "Explain how async streaming works in Python",
  "Write a clean REST API checklist",
  "Summarize the difference between SQLite and Postgres",
  "Give me a Python snippet with error handling",
];

export default function ChatArea({
  messages,
  isStreaming,
  onRegenerate,
  onPickPrompt,
}) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isStreaming]);

  if (messages.length === 0) {
    return (
      <div className="welcome-screen">
        <div className="welcome-badge">
          <Sparkles size={24} />
        </div>
        <h1>Hi, I’m Kishore</h1>
        <p>
          Your private, local AI workspace. Start a conversation below or try a
          sample prompt to test Markdown, code blocks, and streaming.
        </p>
        <div className="starter-grid">
          {STARTER_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              className="starter-card"
              onClick={() => onPickPrompt(prompt)}
            >
              {prompt}
            </button>
          ))}
        </div>
      </div>
    );
  }

  // Find index of the last assistant message for the Regenerate button
  let lastAssistantIndex = -1;
  for (let i = messages.length - 1; i >= 0; i--) {
    if (messages[i].role === "assistant") {
      lastAssistantIndex = i;
      break;
    }
  }

  return (
    <div className="chat-scroll">
      <div className="chat-container">
        {messages.map((msg, idx) => (
          <MessageBubble
            key={msg.id}
            message={msg}
            isLastAssistant={idx === lastAssistantIndex}
            isStreaming={isStreaming}
            onRegenerate={onRegenerate}
          />
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
