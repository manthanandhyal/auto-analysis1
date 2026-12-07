import { Bot, SendHorizontal } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { sampleAnswers, suggestedQuestions } from "@/lib/mock-data";
import { cn } from "@/lib/utils";

type Msg = { role: "user" | "ai"; text: string };
const fallback = "Based on **Sales_Data.xlsx**, I couldn't find an exact match for that question in this demo. Try one of the suggested questions — live answers arrive once the AI engine is connected.";

export function ChatBox({ compact }: { compact?: boolean }) {
  const [msgs, setMsgs] = useState<Msg[]>([
    { role: "user", text: "Which product has the highest sales?" },
    { role: "ai", text: sampleAnswers["Which product has the highest sales?"]! },
  ]);
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => { const el = box.current; if (el) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" }); }, [msgs, typing]);

  const send = (q: string) => {
    const text = q.trim();
    if (!text || typing) return;
    setMsgs((m) => [...m, { role: "user", text }]);
    setInput("");
    setTyping(true);
    setTimeout(() => { setMsgs((m) => [...m, { role: "ai", text: sampleAnswers[text] ?? fallback }]); setTyping(false); }, 900);
  };

  return (
    <div className="flex h-full flex-col">
      <div ref={box} className={cn("flex-1 space-y-4 overflow-y-auto pr-1", compact ? "max-h-72" : "max-h-[60vh] min-h-[320px]")}>
        {msgs.map((m, i) => m.role === "user" ? (
          <div key={i} className="flex justify-end"><p className="max-w-[85%] rounded-2xl rounded-br-md bg-gradient-primary px-4 py-2.5 text-sm text-primary-foreground">{m.text}</p></div>
        ) : (
          <div key={i} className="flex gap-3">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/20 text-primary-glow"><Bot className="h-4 w-4" /></span>
            <div className="max-w-[85%] rounded-2xl rounded-tl-md border border-border bg-secondary/50 px-4 py-2.5 text-sm leading-relaxed [&_strong]:text-primary-glow"><ReactMarkdown>{m.text}</ReactMarkdown></div>
          </div>
        ))}
        {typing && <div className="flex gap-3"><span className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/20 text-primary-glow"><Bot className="h-4 w-4" /></span><p className="animate-pulse rounded-2xl bg-secondary/50 px-4 py-2.5 text-sm text-muted-foreground">Analyzing…</p></div>}
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        {suggestedQuestions.slice(0, compact ? 2 : 4).map((q) => (
          <button key={q} onClick={() => send(q)} className="rounded-full border border-border bg-secondary/40 px-3 py-1.5 text-xs text-muted-foreground transition hover:border-primary/50 hover:text-foreground">{q}</button>
        ))}
      </div>
      <form onSubmit={(e) => { e.preventDefault(); send(input); }} className="mt-3 flex items-center gap-2 rounded-xl border border-input bg-background/50 p-1.5 pl-4">
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask a question about your data..." className="flex-1 bg-transparent text-sm outline-none placeholder:text-muted-foreground" />
        <button type="submit" aria-label="Send" disabled={!input.trim() || typing} className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-primary text-primary-foreground disabled:opacity-50"><SendHorizontal className="h-4 w-4" /></button>
      </form>
    </div>
  );
}
