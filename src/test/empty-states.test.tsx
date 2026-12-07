import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, createRouter, RouterProvider, rootRouteId } from "@tanstack/react-router";
import { describe, expect, it } from "vitest";
import {
  CategoryBarChart,
  ComparisonLineChart,
  CorrelationHeatmap,
  DistributionDonutChart,
  HistogramChart,
  ScatterPlot,
  TrendAreaChart,
} from "@/components/app/charts";
import { InsightList } from "@/components/app/InsightList";
import { DatasetProvider, useDataset } from "@/lib/dataset-context";
import { routeTree } from "@/routeTree.gen";

function ContextProbe() {
  const { activeDataset, history, weeklyActivity, reports, totalMissingFixed, settings } = useDataset();
  return (
    <div>
      <span data-testid="active">{String(activeDataset)}</span>
      <span data-testid="history">{history.length}</span>
      <span data-testid="activity">{weeklyActivity.length}</span>
      <span data-testid="reports">{reports.length}</span>
      <span data-testid="fixed">{totalMissingFixed}</span>
      <span data-testid="name">{settings.fullName}</span>
    </div>
  );
}

describe("Empty states & dynamic data architecture", () => {
  it("matches all application routes", () => {
    const router = createRouter({ routeTree, context: { queryClient: new QueryClient() } });
    const paths = [
      "/",
      "/upload",
      "/data-overview",
      "/data-cleaning",
      "/eda",
      "/visualizations",
      "/insights",
      "/ask",
      "/reports",
      "/settings",
    ];
    for (const p of paths) {
      const matches = router.matchRoutes(p);
      expect(matches.at(-1)?.routeId).not.toBe(rootRouteId);
    }
  });

  it("initializes DatasetProvider with zero dummy data", () => {
    render(
      <DatasetProvider>
        <ContextProbe />
      </DatasetProvider>,
    );
    expect(screen.getByTestId("active").textContent).toBe("null");
    expect(screen.getByTestId("history").textContent).toBe("0");
    expect(screen.getByTestId("activity").textContent).toBe("0");
    expect(screen.getByTestId("reports").textContent).toBe("0");
    expect(screen.getByTestId("fixed").textContent).toBe("0");
    expect(screen.getByTestId("name").textContent).toBe("");
  });

  it("renders empty states for charts and insights when no data is provided", () => {
    render(
      <>
        <TrendAreaChart />
        <ComparisonLineChart />
        <CategoryBarChart />
        <DistributionDonutChart />
        <HistogramChart />
        <ScatterPlot />
        <CorrelationHeatmap />
        <InsightList items={[]} />
      </>,
    );
    expect(screen.getAllByText("Charts will appear after dataset analysis.").length).toBe(7);
    expect(screen.getByText("Upload and analyze a dataset to discover intelligent insights.")).toBeInTheDocument();
  });

  it("renders dashboard empty state without dummy text", async () => {
    const queryClient = new QueryClient();
    const router = createRouter({
      routeTree,
      context: { queryClient },
      history: createMemoryHistory({ initialEntries: ["/"] }),
    });
    await router.load();

    render(
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    );

    expect(await screen.findByText("Welcome to AutoInsight AI")).toBeInTheDocument();
    expect(screen.getByText("No analysis history available.")).toBeInTheDocument();
    expect(screen.queryByText(/Sales_Data\.xlsx/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Divya/i)).not.toBeInTheDocument();
  });
});
