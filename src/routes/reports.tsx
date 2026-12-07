import { createFileRoute, Link } from "@tanstack/react-router";
import { Download, FilePlus2, FileText, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { EmptyState, GhostButton, PageHeader, Panel, PrimaryButton } from "@/components/app/ui";
import { useDataset } from "@/lib/dataset-context";

export const Route = createFileRoute("/reports")({
  head: () => ({
    meta: [
      { title: "Reports – AutoInsight AI" },
      { name: "description", content: "Generated PDF analysis reports with dataset names, dates and downloads." },
      { property: "og:title", content: "Reports – AutoInsight AI" },
      { property: "og:description", content: "Generated PDF analysis reports with dataset names, dates and downloads." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Reports,
});

function Reports() {
  const { activeDataset, reports, isGeneratingPdf, generatePdfReport, downloadReport } = useDataset();

  const handleGenerate = async () => {
    const created = await generatePdfReport();
    if (created) {
      toast.success(`PDF report generated for ${created.dataset}`);
    } else {
      toast.error("Unable to generate PDF report. Ensure the backend server is running.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports"
        subtitle={reports.length > 0 ? `${reports.length} PDF report${reports.length === 1 ? "" : "s"} generated` : "No reports generated yet"}
        actions={
          activeDataset ? (
            <PrimaryButton disabled={isGeneratingPdf} onClick={() => void handleGenerate()}>
              {isGeneratingPdf ? <Loader2 className="h-4 w-4 animate-spin" /> : <FilePlus2 className="h-4 w-4" />}
              {isGeneratingPdf ? "Generating PDF…" : "Generate PDF Report"}
            </PrimaryButton>
          ) : (
            <Link to="/upload">
              <PrimaryButton>Upload Dataset</PrimaryButton>
            </Link>
          )
        }
      />
      {reports.length === 0 ? (
        <Panel title="Generated Reports" icon={FileText}>
          <EmptyState
            icon={FileText}
            title="No reports available yet."
            description={
              activeDataset
                ? `Click "Generate PDF Report" above to export a complete PDF report for ${activeDataset.name}.`
                : "Upload and analyze a dataset to generate downloadable PDF reports."
            }
            action={
              activeDataset ? (
                <PrimaryButton disabled={isGeneratingPdf} onClick={() => void handleGenerate()}>
                  {isGeneratingPdf ? <Loader2 className="h-4 w-4 animate-spin" /> : <FilePlus2 className="h-4 w-4" />}
                  {isGeneratingPdf ? "Generating PDF…" : "Generate PDF Report"}
                </PrimaryButton>
              ) : (
                <Link to="/upload">
                  <PrimaryButton>Upload Dataset</PrimaryButton>
                </Link>
              )
            }
          />
        </Panel>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {reports.map((r) => (
            <div key={r.id} className="glass flex flex-col p-5">
              <div className="flex items-start gap-3">
                <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/15 text-primary-glow">
                  <FileText className="h-5 w-5" />
                </span>
                <div className="min-w-0">
                  <h3 className="font-semibold">{r.title}</h3>
                  <p className="truncate text-sm text-muted-foreground">{r.dataset}</p>
                </div>
              </div>
              <div className="mt-4 flex gap-4 text-xs text-muted-foreground">
                <span>{r.date}</span>
                {typeof r.pages === "number" && <span>{r.pages} pages</span>}
                {r.size && <span>{r.size}</span>}
              </div>
              <GhostButton
                className="mt-5"
                disabled={!r.blobUrl && !r.downloadUrl}
                onClick={() => downloadReport(r)}
              >
                <Download className="h-4 w-4" />
                Download PDF
              </GhostButton>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
