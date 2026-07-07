import { SendHorizonal } from "lucide-react";
import { FormEvent, useState } from "react";
import type { ChatMessage } from "../types";

type Props = {
  messages: ChatMessage[];
  busy: boolean;
  onSend: (message: string) => Promise<void>;
};

export default function ChatPanel({ messages, busy, onSend }: Props) {
  const [draft, setDraft] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    const value = draft.trim();
    if (!value || busy) return;
    setDraft("");
    await onSend(value);
  }

  return (
    <section className="chat-panel">
      <div className="chat-stream">
        {messages.length === 0 && (
          <div className="empty-state">
            <h2>Start a research task</h2>
            <p>Ask for a topic, refine a report, or search prior research memory.</p>
          </div>
        )}
        {messages.map((message, index) => (
          <article key={`${message.role}-${index}`} className={`message ${message.role}`}>
            <div className="message-role">{message.role}</div>
            <div className="message-content">{message.content}</div>
          </article>
        ))}
        {busy && (
          <article className="message assistant pending">
            <div className="message-role">assistant</div>
            <div className="message-content">
              <span className="typing-dot" />
              <span className="typing-dot" />
              <span className="typing-dot" />
              <span className="pending-text">Working through the request...</span>
            </div>
          </article>
        )}
      </div>
      <form className="composer" onSubmit={submit}>
        <textarea
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Ask ResearchFlow to investigate a topic..."
          rows={3}
        />
        <button type="submit" disabled={busy || !draft.trim()} title="Send">
          {busy ? "..." : <SendHorizonal size={18} />}
        </button>
      </form>
    </section>
  );
}
