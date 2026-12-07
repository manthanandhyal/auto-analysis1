import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { AlertCircle, CheckCircle2, FileSpreadsheet, Loader2, UploadCloud, X } from "lucide-react";
import { useRef, useState } from "react";
import { GhostButton, PageHeader, Panel, PrimaryButton } from "@/components/app/ui";
import { useDataset } from "@/lib/dataset-context";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/upload")({
  head: () => ({
    meta: [
      { title: "Upload Dataset – AutoInsight AI" },
      { name: "description", content: "Drag and drop a CSV, XLSX or XLS file to start an automated analysis." },
      { property: "og:title", content: "Upload Dataset – AutoInsight AI" },
      { property: "og:description", content: "Drag and drop a CSV, XLSX or XLS file to start an automated analysis." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Upload,
});

const SUPPORTED_EXTENSIONS = [".csv", ".xlsx", ".xls"];
const MAX_FILE_BYTES = 50 * 1024 * 1024;
const fmt = (b: number) => (b > 1048576 ? (b / 1048576).toFixed(2) + " MB" : (b / 1024).toFixed(1) + " KB");

function Upload() {
  const ref = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();
  const { pendingFile, setPendingFile, analyzeFile, isLoading, uploadProgress, error, clearError } = useDataset();
  const [drag, setDrag] = useState(false);
  const [validationError, setValidationError] = useState("");

  const pick = (f?: File) => {
    if (!f) return;
    if (!SUPPORTED_EXTENSIONS.some((e) => f.name.toLowerCase().endsWith(e))) {
      setValidationError("Please choose a CSV, XLSX or XLS file.");
      return;
    }
    if (f.size === 0) {
      setValidationError("The selected file is empty.");
      return;
    }
    if (f.size > MAX_FILE_BYTES) {
      setValidationError("File exceeds the 50 MB limit.");
      return;
    }
    setValidationError("");
    clearError();
    setPendingFile(f);
  };

  const handleClear = () => {
    setPendingFile(null);
    setValidationError("");
    clearError();
    if (ref.current) ref.current.value = "";
  };

  const handleAnalyze = async () => {
    if (!pendingFile || isLoading) return;
    const ok = await analyzeFile(pendingFile);
    if (ok) {
      await navigate({ to: "/data-overview" });
    }
  };

  const activeError = validationError || error;

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader title="Upload Dataset" subtitle="We'll profile, clean and visualize it automatically." />
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          pick(e.dataTransfer.files[0]);
        }}
        className={cn(
          "glass flex flex-col items-center border-2 border-dashed px-6 py-14 text-center transition",
          drag ? "border-primary bg-primary/10" : "border-border",
        )}
      >
        <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-primary shadow-glow">
          <UploadCloud className="h-8 w-8 text-primary-foreground" />
        </span>
        <h2 className="mt-5 text-xl font-semibold">Drag & drop your file here</h2>
        <p className="mt-1 text-sm text-muted-foreground">Supports CSV, XLSX and XLS · up to 50 MB</p>
        <PrimaryButton className="mt-6" onClick={() => ref.current?.click()} disabled={isLoading}>
          Browse Files
        </PrimaryButton>
        <input
          ref={ref}
          type="file"
          accept=".csv,.xlsx,.xls"
          className="hidden"
          onChange={(e) => pick(e.target.files?.[0])}
        />
        {activeError && (
          <p className="mt-4 flex items-center gap-1.5 text-sm text-destructive">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{activeError}</span>
          </p>
        )}
      </div>

      {pendingFile && (
        <Panel title="Selected file">
          <div className="flex items-center gap-4">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-success/15 text-success">
              <FileSpreadsheet className="h-5 w-5" />
            </span>
            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between gap-2">
                <p className="truncate font-medium">{pendingFile.name}</p>
                <span className="text-xs text-muted-foreground">{fmt(pendingFile.size)}</span>
              </div>
              {isLoading && (
                <div className="mt-2 h-2 overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full bg-gradient-primary transition-all"
                    style={{ width: `${uploadProgress}%` }}
                  />
                </div>
              )}
              <p className="mt-1.5 flex items-center gap-1.5 text-xs text-muted-foreground">
                {isLoading ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin text-primary-glow" />
                    {uploadProgress < 100
                      ? `Uploading… ${uploadProgress}%`
                      : "Processing dataset with Pandas…"}
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="h-3.5 w-3.5 text-success" />
                    File selected and ready for analysis
                  </>
                )}
              </p>
            </div>
            <button
              aria-label="Remove file"
              onClick={handleClear}
              disabled={isLoading}
              className="text-muted-foreground hover:text-foreground disabled:opacity-50"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
          <div className="mt-5 flex justify-end gap-2">
            <GhostButton onClick={handleClear} disabled={isLoading}>
              Cancel
            </GhostButton>
            <PrimaryButton disabled={isLoading} onClick={() => void handleAnalyze()}>
              {isLoading ? "Processing…" : "Analyze Dataset"}
            </PrimaryButton>
          </div>
        </Panel>
      )}
    </div>
  );
}
