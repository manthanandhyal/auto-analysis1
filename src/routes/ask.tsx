import { createFileRoute } from "@tanstack/react-router";
import { MessageSquareText } from "lucide-react";
import { PageHeader, Panel } from "@/components/app/ui";
import { ChatBox } from "@/components/app/ChatBox";

export const Route = createFileRoute("/ask")({
  head: () => ({ meta: [
    { title: "Ask Your Data – AutoInsight AI" }, { name: "description", content: "Ask plain-language questions about your dataset and get instant answers." },
    { property: "og:title", content: "Ask Your Data – AutoInsight AI" }, { property: "og:description", content: "Ask plain-language questions about your dataset and get instant answers." },
    { property: "og:type", content: "website" }, { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: Ask,
});

function Ask() {
  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader title="Ask Your Data" subtitle="Chatting with Sales_Data.xlsx · demo answers" />
      <Panel title="Conversation" icon={MessageSquareText}><ChatBox /></Panel>
    </div>
  );
}
