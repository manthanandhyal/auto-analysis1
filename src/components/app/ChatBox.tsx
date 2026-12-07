import { Link } from "@tanstack/react-router";
import { AlertCircle, Bot, MessageSquareText, SendHorizontal } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { useDataset } from "@/lib/dataset-context";
import type { ChatMessage } from "@/lib/dataset-types";
import { cn } from "@/lib/utils";
import { EmptyState, PrimaryButton } from "./ui";

export function ChatBox({ compact }: { compact?: boolean }) {
  const { activeDataset, askQuestion } = useDataset();
  const [msgs, setMsgs] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    if (typeof el.scrollTo === "function") {
      el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
    } else {
      el.scrollTop = el.scrollHeight;
    }
  }, [msgs, typing]);

  if (!activeDataset) {
    return (
      <EmptyState
        icon={MessageSquareText}
        title="No dataset loaded"
        description="Upload and analyze a dataset to ask questions about your data."
        compact={compact}
        action={
          <Link to="/upload">
            <PrimaryButton>Upload Dataset</PrimaryButton>
          </Link>
        }
      />
    );
  }

  const send = async (q: string) => {
    const text = q.trim();
    if (!text || typing) return;
    setMsgs((m) => [...m, { role: "user", text }]);
    setInput("");
    setChatError(null);
    setTyping(true);
    try {
      const answer = await askQuestion(text);
      setMsgs((m) => [...m, { role: "ai", text: answer }]);
    } catch (err) {
      setChatError(err instanceof Error ? err.message : "Unable to answer your question right now.");
    } finally {
      setTyping(false);
    }
  };

  const suggestions = activeDataset.suggestedQuestions ?? [];

  return (
    <div className="flex h-full flex-col">
      <div
        ref={box}
        className={cn(
          "flex-1 space-y-4 overflow-y-auto pr-1",
          compact ? "max-h-72" : "max-h-[60vh] min-h-[320px]",
        )}
      >
        {msgs.length === 0 && !typing && (
          <EmptyState
            icon={Bot}
            title={`Ask anything about ${activeDataset.name}`}
            description="Enter a question below to explore patterns, outliers, and metrics in your uploaded dataset."
            compact
          />
        )}
        {msgs.map((m, i) =>
          m.role === "user" ? (
            <div key={i} className="flex justify-end">
              <p className="max-w-[85%] rounded-2xl rounded-br-md bg-gradient-primary px-4 py-2.5 text-sm text-primary-foreground">
                {m.text}
              </p>
            </div>
          ) : (
            <div key={i} className="flex gap-3">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/20 text-primary-glow">
                <Bot className="h-4 w-4" />
              </span>
              <div className="max-w-[85%] rounded-2xl rounded-tl-md border border-border bg-secondary/50 px-4 py-2.5 text-sm leading-relaxed [&_strong]:text-primary-glow">
                <ReactMarkdown>{m.text}</ReactMarkdown>
              </div>
            </div>
          ),
        )}
        {typing && (
          <div className="flex gap-3">
            <span className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/20 text-primary-glow">
              <Bot className="h-4 w-4" />
            </span>
            <p className="animate-pulse rounded-2xl bg-secondary/50 px-4 py-2.5 text-sm text-muted-foreground">
              Analyzing…
            </p>
          </div>
        )}
        {chatError && (
          <div className="flex items-center gap-2 rounded-xl border border-destructive/40 bg-destructive/10 px-3.5 py-2.5 text-xs text-destructive">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{chatError}</span>
          </div>
        )}
      </div>

      {suggestions.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {suggestions.slice(0, compact ? 2 : 4).map((q) => (
            <button
              key={q}
              onClick={() => void send(q)}
              className="rounded-full border border-border bg-secondary/40 px-3 py-1.5 text-xs text-muted-foreground transition hover:border-primary/50 hover:text-foreground"
            >
              {q}
            </button>
          ))}
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void send(input);
        }}
        className="mt-3 flex items-center gap-2 rounded-xl border border-input bg-background/50 p-1.5 pl-4"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question about your data..."
          className="flex-1 bg-transparent text-sm outline-none placeholder:text-muted-foreground"
        />
        <button
          type="submit"
          aria-label="Send"
          disabled={!input.trim() || typing}
          className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-primary text-primary-foreground disabled:opacity-50"
        >
          <SendHorizontal className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
}
