import { createFileRoute } from "@tanstack/react-router";
import { Download, FileText } from "lucide-react";
import { toast } from "sonner";
import { GhostButton, PageHeader } from "@/components/app/ui";
import { reports } from "@/lib/mock-data";

export const Route = createFileRoute("/reports")({
  head: () => ({ meta: [
    { title: "Reports – AutoInsight AI" }, { name: "description", content: "Previous analysis reports with dataset names, dates and PDF downloads." },
    { property: "og:title", content: "Reports – AutoInsight AI" }, { property: "og:description", content: "Previous analysis reports with dataset names, dates and PDF downloads." },
    { property: "og:type", content: "website" }, { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: Reports,
});

function Reports() {
  return (
    <div className="space-y-6">
      <PageHeader title="Reports" subtitle={`${reports.length} reports generated`} />
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {reports.map((r) => (
          <div key={r.title} className="glass flex flex-col p-5">
            <div className="flex items-start gap-3">
              <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/15 text-primary-glow"><FileText className="h-5 w-5" /></span>
              <div className="min-w-0"><h3 className="font-semibold">{r.title}</h3><p className="truncate text-sm text-muted-foreground">{r.dataset}</p></div>
            </div>
            <div className="mt-4 flex gap-4 text-xs text-muted-foreground"><span>{r.date}</span><span>{r.pages} pages</span><span>{r.size}</span></div>
            <GhostButton className="mt-5" onClick={() => toast.success(`${r.title}.pdf is ready (demo)`)}><Download className="h-4 w-4" />Download PDF</GhostButton>
          </div>
        ))}
      </div>
    </div>
  );
}
