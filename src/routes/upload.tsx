import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { CheckCircle2, FileSpreadsheet, UploadCloud, X } from "lucide-react";
import { useRef, useState } from "react";
import { GhostButton, PageHeader, Panel, PrimaryButton } from "@/components/app/ui";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/upload")({
  head: () => ({ meta: [
    { title: "Upload Dataset – AutoInsight AI" }, { name: "description", content: "Drag and drop a CSV, XLSX or XLS file to start an automated analysis." },
    { property: "og:title", content: "Upload Dataset – AutoInsight AI" }, { property: "og:description", content: "Drag and drop a CSV, XLSX or XLS file to start an automated analysis." },
    { property: "og:type", content: "website" }, { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: Upload,
});

const ok = [".csv", ".xlsx", ".xls"];
const fmt = (b: number) => (b > 1048576 ? (b / 1048576).toFixed(2) + " MB" : (b / 1024).toFixed(1) + " KB");

function Upload() {
  const ref = useRef<HTMLInputElement>(null);
  const nav = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [drag, setDrag] = useState(false);
  const [err, setErr] = useState("");
  const [progress, setProgress] = useState(0);
  const pick = (f?: File) => {
    if (!f) return;
    if (!ok.some((e) => f.name.toLowerCase().endsWith(e))) { setErr("Please choose a CSV, XLSX or XLS file."); return; }
    setErr(""); setFile(f); setProgress(0);
    let p = 0; const t = setInterval(() => { p += 8 + Math.random() * 14; if (p >= 100) { p = 100; clearInterval(t); } setProgress(Math.round(p)); }, 160);
  };
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader title="Upload Dataset" subtitle="We'll profile, clean and visualize it automatically." />
      <div onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]); }}
        className={cn("glass flex flex-col items-center border-2 border-dashed px-6 py-14 text-center transition", drag ? "border-primary bg-primary/10" : "border-border")}>
        <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-primary shadow-glow"><UploadCloud className="h-8 w-8 text-primary-foreground" /></span>
        <h2 className="mt-5 text-xl font-semibold">Drag & drop your file here</h2>
        <p className="mt-1 text-sm text-muted-foreground">Supports CSV, XLSX and XLS · up to 50 MB</p>
        <PrimaryButton className="mt-6" onClick={() => ref.current?.click()}>Browse Files</PrimaryButton>
        <input ref={ref} type="file" accept=".csv,.xlsx,.xls" className="hidden" onChange={(e) => pick(e.target.files?.[0])} />
        {err && <p className="mt-4 text-sm text-destructive">{err}</p>}
      </div>
      {file && (
        <Panel title="Selected file">
          <div className="flex items-center gap-4">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-success/15 text-success"><FileSpreadsheet className="h-5 w-5" /></span>
            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between gap-2"><p className="truncate font-medium">{file.name}</p><span className="text-xs text-muted-foreground">{fmt(file.size)}</span></div>
              <div className="mt-2 h-2 overflow-hidden rounded-full bg-muted"><div className="h-full rounded-full bg-gradient-primary transition-all" style={{ width: progress + "%" }} /></div>
              <p className="mt-1.5 flex items-center gap-1 text-xs text-muted-foreground">{progress < 100 ? `Uploading… ${progress}%` : <><CheckCircle2 className="h-3.5 w-3.5 text-success" />Upload complete</>}</p>
            </div>
            <button aria-label="Remove file" onClick={() => setFile(null)} className="text-muted-foreground hover:text-foreground"><X className="h-5 w-5" /></button>
          </div>
          <div className="mt-5 flex justify-end gap-2">
            <GhostButton onClick={() => setFile(null)}>Cancel</GhostButton>
            <PrimaryButton disabled={progress < 100} onClick={() => nav({ to: "/data-overview" })}>Analyze Dataset</PrimaryButton>
          </div>
        </Panel>
      )}
    </div>
  );
}
