# Kishore — Future Enhancements Roadmap

Kishore's architecture is intentionally prepared for these upgrades without rewriting the core app:

1. **Document Uploads & Analysis (PDF / TXT / Markdown)**
   - Extract text on the backend (`pypdf` / `python-docx`) and store source references inside the existing `messages.metadata_json` column.
2. **Personal Knowledge Base & RAG**
   - Chunk and embed personal notes/PDFs locally (e.g., SQLite vector extension, FAISS, or Chroma).
   - Inject retrieved context chunks inside `ChatService` right before calling the LLM provider.
3. **Multiple AI Providers & Model Switcher**
   - Add adapters inheriting from `BaseLLMProvider` for OpenAI, Anthropic, Google Gemini, or local Ollama models alongside **Brain**.
4. **Image Understanding (Vision)**
   - Extend `ChatMessage` and `metadata_json` to support base64/local image attachments for vision-capable models.
5. **Voice Input & Output**
   - Browser Web Speech API or local Whisper (STT) + TTS playback button on assistant messages.
6. **AI Agents & Tool Calling**
   - Register safe local tools (calculator, web search, note lookup, code runner) in a dedicated tool-runner module plugged into `ChatService`.
7. **Export / Import Conversations**
   - Export any conversation to Markdown, JSON, or PDF for backups.
