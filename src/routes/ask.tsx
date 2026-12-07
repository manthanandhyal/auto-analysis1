import { createFileRoute } from "@tanstack/react-router";
import { MessageSquareText } from "lucide-react";
import { ChatBox } from "@/components/app/ChatBox";
import { PageHeader, Panel } from "@/components/app/ui";
import { useDataset } from "@/lib/dataset-context";

export const Route = createFileRoute("/ask")({
  head: () => ({
    meta: [
      { title: "Ask Your Data – AutoInsight AI" },
      { name: "description", content: "Ask plain-language questions about your dataset and get instant answers." },
      { property: "og:title", content: "Ask Your Data – AutoInsight AI" },
      { property: "og:description", content: "Ask plain-language questions about your dataset and get instant answers." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Ask,
});

function Ask() {
  const { activeDataset } = useDataset();
  const subtitle = activeDataset
    ? `Chatting with ${activeDataset.name}`
    : "Ask plain-language questions once a dataset is uploaded";

  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader title="Ask Your Data" subtitle={subtitle} />
      <Panel title="Conversation" icon={MessageSquareText}>
        <ChatBox />
      </Panel>
    </div>
  );
}
