import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, createRouter, rootRouteId, RouterProvider } from "@tanstack/react-router";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { routeTree } from "@/routeTree.gen";

afterEach(() => {
  cleanup();
});

const APP_ROUTES: ReadonlyArray<{ path: string; expectedText: string }> = [
  { path: "/", expectedText: "Welcome to AutoInsight AI" },
  { path: "/upload", expectedText: "We'll profile, clean and visualize it automatically." },
  { path: "/data-overview", expectedText: "No dataset uploaded yet." },
  { path: "/data-cleaning", expectedText: "No dataset loaded for cleaning." },
  { path: "/eda", expectedText: "No statistical analysis available yet." },
  { path: "/visualizations", expectedText: "Charts will appear after dataset analysis." },
  {
    path: "/insights",
    expectedText: "Upload and analyze a dataset to discover intelligent insights.",
  },
  { path: "/ask", expectedText: "Ask plain-language questions once a dataset is uploaded" },
  { path: "/reports", expectedText: "No reports available yet." },
  { path: "/settings", expectedText: "Analysis Preferences" },
];

describe("App routing", () => {
  it("matches every application route instead of falling back to not found", () => {
    const router = createRouter({ routeTree, context: { queryClient: new QueryClient() } });

    for (const { path } of APP_ROUTES) {
      const matches = router.matchRoutes(path);
      expect(matches.at(-1)?.routeId).not.toBe(rootRouteId);
    }
  });

  it.each(APP_ROUTES)("loads and renders $path without error or 404 fallback", async ({ path, expectedText }) => {
    const queryClient = new QueryClient();
    const router = createRouter({
      routeTree,
      context: { queryClient },
      history: createMemoryHistory({ initialEntries: [path] }),
    });

    await router.load();

    render(
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    );

    expect(await screen.findByText(expectedText)).toBeInTheDocument();
    expect(screen.queryByText("Page not found")).not.toBeInTheDocument();
    expect(screen.queryByText("This page didn't load")).not.toBeInTheDocument();
  });
});
