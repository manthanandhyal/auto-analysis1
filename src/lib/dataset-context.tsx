import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type {
  ActivityPoint,
  DatasetAnalysis,
  DatasetHistoryItem,
  ReportItem,
  UserSettings,
} from "./dataset-types";

const SETTINGS_STORAGE_KEY = "autoinsight.settings";
const DEFAULT_API_BASE_URL = "http://localhost:8000";

export const getApiBaseUrl = (): string => {
  const configured = import.meta.env.VITE_API_BASE_URL;
  return (configured && configured.trim() ? configured.trim() : DEFAULT_API_BASE_URL).replace(/\/+$/, "");
};

const defaultSettings: UserSettings = {
  fullName: "",
  email: "",
  autoClean: true,
  autoInsights: true,
  detectOutliers: false,
  emailOnComplete: true,
  weeklySummary: true,
};

export interface DatasetContextValue {
  activeDataset: DatasetAnalysis | null;
  history: DatasetHistoryItem[];
  weeklyActivity: ActivityPoint[];
  reports: ReportItem[];
  totalMissingFixed: number;
  isLoading: boolean;
  isGeneratingPdf: boolean;
  uploadProgress: number;
  error: string | null;
  pendingFile: File | null;
  settings: UserSettings;
  setPendingFile: (file: File | null) => void;
  setActiveDataset: (dataset: DatasetAnalysis | null) => void;
  analyzeFile: (file: File, sheetName?: string) => Promise<boolean>;
  clearError: () => void;
  applyCleaningFixes: (stepIds: string[]) => Promise<boolean>;
  resetCleaning: () => Promise<boolean>;
  askQuestion: (question: string) => Promise<string>;
  generatePdfReport: (datasetId?: string) => Promise<ReportItem | null>;
  downloadReport: (report: ReportItem) => void;
  refreshReports: () => Promise<void>;
  updateSettings: (next: UserSettings) => void;
}

const DatasetContext = createContext<DatasetContextValue | null>(null);

function uploadDatasetRequest(
  file: File,
  sheetName: string | undefined,
  onProgress: (percent: number) => void,
): Promise<DatasetAnalysis> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const formData = new FormData();
    formData.append("file", file);
    if (sheetName) {
      formData.append("sheet_name", sheetName);
    }

    xhr.open("POST", `${getApiBaseUrl()}/api/dataset/upload`);

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && event.total > 0) {
        onProgress(Math.min(100, Math.round((event.loaded / event.total) * 100)));
      }
    };

    xhr.onload = () => {
      onProgress(100);
      let payload: unknown = null;
      try {
        payload = xhr.responseText ? JSON.parse(xhr.responseText) : null;
      } catch {
        // Non-JSON response body
      }

      if (xhr.status >= 200 && xhr.status < 300 && payload && typeof payload === "object") {
        resolve(payload as DatasetAnalysis);
        return;
      }

      const detail =
        payload && typeof payload === "object" && "detail" in payload && typeof (payload as { detail?: unknown }).detail === "string"
          ? (payload as { detail: string }).detail
          : `Upload failed with status ${xhr.status || "error"}.`;
      reject(new Error(detail));
    };

    xhr.onerror = async () => {
      const apiBase = getApiBaseUrl();
      try {
        const health = await fetch(`${apiBase}/api/health`);
        if (health.ok) {
          reject(
            new Error(
              `Upload request to ${apiBase}/api/dataset/upload was blocked or failed (check CORS origin or file size).`,
            ),
          );
          return;
        }
      } catch {
        // Server itself is unreachable
      }
      reject(
        new Error(
          `Could not reach the processing server at ${apiBase}. Make sure the FastAPI backend is running.`,
        ),
      );
    };

    xhr.send(formData);
  });
}

async function parseErrorDetail(response: Response, fallback: string): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body?.detail === "string" && body.detail.trim()) {
      return body.detail;
    }
  } catch {
    // Ignore non-JSON error payload
  }
  return fallback;
}

/**
 * Provides dynamic dataset, analysis history, cleaning, AI Q&A, report, and preference state.
 * Starts completely empty until real datasets are uploaded and processed.
 */
export function DatasetProvider({ children }: { children: ReactNode }) {
  const [activeDataset, setActiveDataset] = useState<DatasetAnalysis | null>(null);
  const [history, setHistory] = useState<DatasetHistoryItem[]>([]);
  const [weeklyActivity, setWeeklyActivity] = useState<ActivityPoint[]>([]);
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [totalMissingFixed, setTotalMissingFixed] = useState<number>(0);
  const [isLoading, setIsLoading] = useState(false);
  const [isGeneratingPdf, setIsGeneratingPdf] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const [settings, setSettings] = useState<UserSettings>(defaultSettings);

  const refreshReports = useCallback(async () => {
    try {
      const response = await fetch(`${getApiBaseUrl()}/api/reports`);
      if (!response.ok) return;
      const data = (await response.json()) as { reports?: ReportItem[] };
      if (Array.isArray(data.reports)) {
        setReports(data.reports);
      }
    } catch {
      // Backend may be offline during initial page load or unit tests
    }
  }, []);

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(SETTINGS_STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as Partial<UserSettings>;
        setSettings((prev) => ({ ...prev, ...parsed }));
      }
    } catch {
      // Ignore unavailable or malformed local storage
    }
    void refreshReports();
  }, [refreshReports]);

  const updateSettings = useCallback((next: UserSettings) => {
    setSettings(next);
    try {
      window.localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(next));
    } catch {
      // Ignore storage write errors
    }
  }, []);

  const clearError = useCallback(() => setError(null), []);

  const analyzeFile = useCallback(async (file: File, sheetName?: string): Promise<boolean> => {
    setPendingFile(file);
    setIsLoading(true);
    setUploadProgress(0);
    setError(null);

    try {
      const result = await uploadDatasetRequest(file, sheetName, setUploadProgress);
      setActiveDataset(result);
      setHistory((prev) => [
        {
          id: result.id,
          name: result.name,
          rows: result.rowCount,
          cols: result.columnCount,
          uploadedAt: result.uploadedAt,
          status: result.status,
        },
        ...prev,
      ]);

      const weekday = new Date().toLocaleDateString("en-US", { weekday: "short" });
      setWeeklyActivity((prev) => {
        const existing = prev.find((p) => p.day === weekday);
        if (existing) {
          return prev.map((p) =>
            p.day === weekday ? { ...p, datasets: p.datasets + 1, rows: p.rows + result.rowCount } : p,
          );
        }
        return [...prev, { day: weekday, datasets: 1, rows: result.rowCount }];
      });

      return true;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to process dataset.");
      return false;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const applyCleaningFixes = useCallback(
    async (stepIds: string[]): Promise<boolean> => {
      if (!activeDataset) {
        setError("No dataset is currently loaded for cleaning.");
        return false;
      }
      setIsLoading(true);
      setError(null);
      try {
        const response = await fetch(`${getApiBaseUrl()}/api/dataset/${activeDataset.id}/clean`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ step_ids: stepIds }),
        });
        if (!response.ok) {
          throw new Error(await parseErrorDetail(response, "Failed to apply cleaning fixes."));
        }
        const updated = (await response.json()) as DatasetAnalysis;
        setActiveDataset(updated);
        const fixedDelta = updated.cleaningSummary?.missingFixedDelta ?? 0;
        if (fixedDelta > 0) {
          setTotalMissingFixed((prev) => prev + fixedDelta);
        }
        setHistory((prev) =>
          prev.map((h) =>
            h.id === updated.id ? { ...h, rows: updated.rowCount, cols: updated.columnCount } : h,
          ),
        );
        return true;
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to apply cleaning fixes.");
        return false;
      } finally {
        setIsLoading(false);
      }
    },
    [activeDataset],
  );

  const resetCleaning = useCallback(async (): Promise<boolean> => {
    if (!activeDataset) return false;
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetch(`${getApiBaseUrl()}/api/dataset/${activeDataset.id}/clean/reset`, {
        method: "POST",
      });
      if (!response.ok) {
        throw new Error(await parseErrorDetail(response, "Failed to reset dataset."));
      }
      const restored = (await response.json()) as DatasetAnalysis;
      setActiveDataset(restored);
      setHistory((prev) =>
        prev.map((h) =>
          h.id === restored.id ? { ...h, rows: restored.rowCount, cols: restored.columnCount } : h,
        ),
      );
      return true;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reset dataset.");
      return false;
    } finally {
      setIsLoading(false);
    }
  }, [activeDataset]);

  const askQuestion = useCallback(
    async (question: string): Promise<string> => {
      if (!activeDataset) {
        throw new Error("Please upload and analyze a dataset before asking questions.");
      }
      const response = await fetch(`${getApiBaseUrl()}/api/dataset/${activeDataset.id}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      if (!response.ok) {
        throw new Error(await parseErrorDetail(response, "Failed to answer question."));
      }
      const data = (await response.json()) as { answer: string };
      return data.answer;
    },
    [activeDataset],
  );

  const downloadReport = useCallback((report: ReportItem) => {
    if (!report.downloadUrl) return;
    const url = report.downloadUrl.startsWith("http")
      ? report.downloadUrl
      : `${getApiBaseUrl()}${report.downloadUrl}`;
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = report.fileName ?? `${report.title}.pdf`;
    anchor.target = "_blank";
    anchor.rel = "noopener noreferrer";
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
  }, []);

  const generatePdfReport = useCallback(
    async (datasetId?: string): Promise<ReportItem | null> => {
      const targetId = datasetId ?? activeDataset?.id;
      if (!targetId) {
        setError("Please upload and analyze a dataset before generating a PDF report.");
        return null;
      }
      setIsGeneratingPdf(true);
      setError(null);
      try {
        const response = await fetch(`${getApiBaseUrl()}/api/reports/generate`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ dataset_id: targetId }),
        });
        if (!response.ok) {
          throw new Error(await parseErrorDetail(response, "Failed to generate PDF report."));
        }
        const report = (await response.json()) as ReportItem;
        setReports((prev) => [report, ...prev.filter((r) => r.id !== report.id)]);
        downloadReport(report);
        return report;
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to generate PDF report.");
        return null;
      } finally {
        setIsGeneratingPdf(false);
      }
    },
    [activeDataset, downloadReport],
  );

  const value = useMemo<DatasetContextValue>(
    () => ({
      activeDataset,
      history,
      weeklyActivity,
      reports,
      totalMissingFixed,
      isLoading,
      isGeneratingPdf,
      uploadProgress,
      error,
      pendingFile,
      settings,
      setPendingFile,
      setActiveDataset,
      analyzeFile,
      clearError,
      applyCleaningFixes,
      resetCleaning,
      askQuestion,
      generatePdfReport,
      downloadReport,
      refreshReports,
      updateSettings,
    }),
    [
      activeDataset,
      history,
      weeklyActivity,
      reports,
      totalMissingFixed,
      isLoading,
      isGeneratingPdf,
      uploadProgress,
      error,
      pendingFile,
      settings,
      analyzeFile,
      clearError,
      applyCleaningFixes,
      resetCleaning,
      askQuestion,
      generatePdfReport,
      downloadReport,
      refreshReports,
      updateSettings,
    ],
  );

  return <DatasetContext.Provider value={value}>{children}</DatasetContext.Provider>;
}

/** Access the current dataset, analysis results, loading/error state, and actions. */
export function useDataset(): DatasetContextValue {
  const ctx = useContext(DatasetContext);
  if (!ctx) {
    throw new Error("useDataset must be used within a DatasetProvider");
  }
  return ctx;
}
