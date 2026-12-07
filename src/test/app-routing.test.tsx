import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, createRouter, rootRouteId, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { LoadingState } from "@/components/app/ui";
import { routeTree } from "@/routeTree.gen";

afterEach(() => {
  cleanup();
});

const APP_ROUTES: ReadonlyArray<{ path: string; expectedText: string; isHeading?: boolean }> = [
  { path: "/", expectedText: "Welcome to AutoInsight AI" },
  { path: "/upload", expectedText: "Upload Dataset", isHeading: true },
  { path: "/data-overview", expectedText: "Data Overview", isHeading: true },
  { path: "/data-cleaning", expectedText: "Data Cleaning", isHeading: true },
  { path: "/eda", expectedText: "EDA & Statistics", isHeading: true },
  { path: "/visualizations", expectedText: "Visualizations", isHeading: true },
  { path: "/insights", expectedText: "AI Insights", isHeading: true },
  { path: "/ask", expectedText: "Ask Your Data", isHeading: true },
  { path: "/reports", expectedText: "Reports", isHeading: true },
  { path: "/settings", expectedText: "Settings", isHeading: true },
];

describe("App routing", () => {
  it("matches every application route instead of falling back to not found", () => {
    const router = createRouter({ routeTree, context: { queryClient: new QueryClient() } });

    for (const { path } of APP_ROUTES) {
      const matches = router.matchRoutes(path);
      expect(matches.at(-1)?.routeId).not.toBe(rootRouteId);
    }
  });

  it.each(APP_ROUTES)(
    "loads and renders $path without error, 404, or Lovable branding",
    async ({ path, expectedText, isHeading }) => {
      const queryClient = new QueryClient();
      const router = createRouter({
        routeTree,
        context: { queryClient },
        history: createMemoryHistory({ initialEntries: [path] }),
      });

      await router.load();

      const { container } = render(
        <QueryClientProvider client={queryClient}>
          <RouterProvider router={router} />
        </QueryClientProvider>,
      );

      const target = isHeading
        ? await screen.findByRole("heading", { level: 1, name: expectedText })
        : await screen.findByText(expectedText);
      expect(target).toBeInTheDocument();
      expect(screen.queryByText("Page not found")).not.toBeInTheDocument();
      expect(screen.queryByText("This page didn't load")).not.toBeInTheDocument();
      expect(container.textContent ?? "").not.toMatch(/lovable/i);
      const links = Array.from(container.querySelectorAll("a"));
      expect(links.some((a) => /lovable/i.test(a.getAttribute("href") ?? ""))).toBe(false);
    },
  );

  it("keeps AutoInsight AI logo in sidebar and header and navigates to / on click", async () => {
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

    expect(await screen.findByText("We'll profile, clean and visualize it automatically.")).toBeInTheDocument();
    const logoLink = screen.getByRole("link", { name: /AutoInsight AI/i });
    expect(logoLink).toHaveAttribute("href", "/");

    fireEvent.click(logoLink);
    expect(await screen.findByText("Welcome to AutoInsight AI")).toBeInTheDocument();
  });

  it("renders LoadingState without Lovable branding", () => {
    const { container } = render(<LoadingState />);
    expect(screen.getByText("Processing dataset...")).toBeInTheDocument();
    expect(container.textContent ?? "").not.toMatch(/lovable/i);
  });
});
