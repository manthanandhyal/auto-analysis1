import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, createRouter, RouterProvider } from "@tanstack/react-router";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { routeTree } from "@/routeTree.gen";

describe("Frontend upload integration", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("sends FormData via POST to /api/dataset/upload without breaking multipart headers and navigates to Data Overview", async () => {
    const sentRequests: Array<{ method: string; url: string; body: unknown; headers: Record<string, string> }> = [];

    class MockXHR {
      method = "";
      url = "";
      headers: Record<string, string> = {};
      status = 0;
      responseText = "";
      upload: { onprogress: ((e: ProgressEvent) => void) | null } = { onprogress: null };
      onload: (() => void) | null = null;
      onerror: (() => void) | null = null;

      open(method: string, url: string) {
        this.method = method;
        this.url = url;
      }

      setRequestHeader(key: string, value: string) {
        this.headers[key] = value;
      }

      send(body: unknown) {
        sentRequests.push({ method: this.method, url: this.url, body, headers: { ...this.headers } });
        this.upload.onprogress?.({ lengthComputable: true, loaded: 100, total: 100 } as ProgressEvent);
        this.status = 200;
        this.responseText = JSON.stringify({
          id: "test-123",
          name: "autoinsight_sales_test_dataset.xlsx",
          uploadedAt: "Dec 7, 2026 · 8:20 PM",
          status: "Completed",
          sheetName: "Sales",
          sheetNames: ["Sales"],
          rowCount: 122,
          columnCount: 16,
          missingCount: 8,
          missingPercentage: 0.41,
          duplicateCount: 2,
          duplicatePercentage: 1.64,
          qualityScore: 99,
          columns: ["Order_ID", "Product", "Revenue_INR"],
          columnTypes: { Order_ID: "Categorical", Product: "Categorical", Revenue_INR: "Numeric" },
          dateColumns: [],
          previewRows: [
            { Order_ID: "ORD-001", Product: "Laptop", Revenue_INR: 75000 },
            { Order_ID: "ORD-002", Product: "Monitor", Revenue_INR: null },
          ],
          statsSummary: [],
          missingByColumn: [],
          cleaningSteps: [],
          insights: [],
          charts: {},
          plotlyCharts: [],
          suggestedQuestions: [],
        });
        this.onload?.();
      }
    }

    vi.stubGlobal("XMLHttpRequest", MockXHR);

    const queryClient = new QueryClient();
    const router = createRouter({
      routeTree,
      context: { queryClient },
      history: createMemoryHistory({ initialEntries: ["/upload"] }),
    });
    await router.load();

    render(
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    );

    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
    expect(fileInput).toBeTruthy();

    const testFile = new File(["dummy-xlsx-bytes"], "autoinsight_sales_test_dataset.xlsx", {
      type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    });
    fireEvent.change(fileInput, { target: { files: [testFile] } });

    const analyzeBtn = await screen.findByRole("button", { name: /analyze dataset/i });
    fireEvent.click(analyzeBtn);

    await waitFor(() => {
      expect(screen.getByText("Analysis Overview")).toBeInTheDocument();
    });

    expect(sentRequests).toHaveLength(1);
    expect(sentRequests[0]?.method).toBe("POST");
    expect(sentRequests[0]?.url).toBe("http://localhost:8000/api/dataset/upload");
    expect(sentRequests[0]?.body).toBeInstanceOf(FormData);
    expect((sentRequests[0]?.body as FormData).get("file")).toBe(testFile);
    expect(sentRequests[0]?.headers["Content-Type"]).toBeUndefined();

    expect(screen.getByText("autoinsight_sales_test_dataset.xlsx")).toBeInTheDocument();
    expect(screen.getByText("122")).toBeInTheDocument();
    expect(screen.getByText("16")).toBeInTheDocument();
    expect(screen.getByText("8")).toBeInTheDocument();
    expect(screen.getByText("2")).toBeInTheDocument();
    expect(screen.getByText("ORD-001")).toBeInTheDocument();
  });
});
