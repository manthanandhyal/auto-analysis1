import { BarChart3, Download } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { PlotlyFigure } from "@/lib/dataset-types";
import { EmptyState } from "./ui";

/**
 * SSR-safe interactive Plotly wrapper with responsive ResizeObserver and PNG export.
 * Dynamically imports `plotly.js-dist-min` on the client so SSR bundles never evaluate browser globals.
 */
export function PlotlyChart({
  figure,
  height,
  exportName = "autoinsight-chart",
  showDownload = false,
  emptyMessage = "Charts will appear after dataset analysis.",
}: {
  figure?: PlotlyFigure | undefined;
  height?: number | undefined;
  exportName?: string | undefined;
  showDownload?: boolean | undefined;
  emptyMessage?: string | undefined;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || !figure || !figure.data || figure.data.length === 0) {
      setReady(false);
      return;
    }

    let cancelled = false;
    let plotlyModule: typeof import("plotly.js-dist-min") | null = null;
    let observer: ResizeObserver | null = null;

    const safeFileName = exportName.toLowerCase().replace(/[^a-z0-9_-]+/g, "_");

    const renderPlot = async () => {
      try {
        plotlyModule = await import("plotly.js-dist-min");
        if (cancelled || !containerRef.current) return;

        const mergedLayout: Record<string, unknown> = {
          ...(figure.layout ?? {}),
          autosize: true,
          ...(typeof height === "number" ? { height } : {}),
        };

        await plotlyModule.react(containerRef.current, figure.data, mergedLayout, {
          responsive: true,
          displaylogo: false,
          modeBarButtonsToRemove: ["lasso2d", "select2d"],
          toImageButtonOptions: {
            format: "png",
            filename: safeFileName,
            scale: 2,
          },
        });
        if (!cancelled) setReady(true);

        if (typeof ResizeObserver !== "undefined" && containerRef.current) {
          observer = new ResizeObserver(() => {
            if (plotlyModule && containerRef.current) {
              try {
                plotlyModule.Plots.resize(containerRef.current);
              } catch {
                // Ignore resize errors
              }
            }
          });
          observer.observe(containerRef.current);
        }
      } catch {
        // Ignore render errors during unmount or jsdom test environments
      }
    };

    void renderPlot();

    const handleResize = () => {
      if (plotlyModule && containerRef.current) {
        plotlyModule.Plots.resize(containerRef.current);
      }
    };
    window.addEventListener("resize", handleResize);

    return () => {
      cancelled = true;
      setReady(false);
      window.removeEventListener("resize", handleResize);
      observer?.disconnect();
      if (plotlyModule && el) {
        try {
          plotlyModule.purge(el);
        } catch {
          // Ignore cleanup errors
        }
      }
    };
  }, [figure, height, exportName]);

  const handleDownloadPng = async () => {
    if (!containerRef.current) return;
    try {
      const plotlyModule = await import("plotly.js-dist-min");
      const safeFileName = exportName.toLowerCase().replace(/[^a-z0-9_-]+/g, "_");
      await plotlyModule.downloadImage(containerRef.current, {
        format: "png",
        filename: safeFileName,
        scale: 2,
      });
    } catch {
      // Ignore if canvas unavailable
    }
  };

  if (!figure || !figure.data || figure.data.length === 0) {
    return <EmptyState icon={BarChart3} title={emptyMessage} compact />;
  }

  return (
    <div className="relative w-full">
      {showDownload && ready && (
        <button
          type="button"
          onClick={() => void handleDownloadPng()}
          title="Download chart as PNG"
          className="mb-2 ml-auto flex items-center gap-1.5 rounded-lg border border-border bg-secondary/60 px-2.5 py-1 text-xs font-medium text-muted-foreground transition hover:border-primary/50 hover:text-foreground"
        >
          <Download className="h-3.5 w-3.5" />
          PNG
        </button>
      )}
      <div ref={containerRef} className="w-full" style={{ minHeight: height ?? 300 }} />
    </div>
  );
}
