import { defineConfig } from "@lovable.dev/vite-tanstack-config";

const isVercel = process.env["VERCEL"] === "1";

export default defineConfig({
  ...(isVercel ? { nitro: false } : {}),
  tanstackStart: {
    // Redirect TanStack Start's bundled server entry to src/server.ts (our SSR error wrapper).
    // nitro/vite builds from this
    server: { entry: "server" },
    ...(isVercel ? { spa: { enabled: true, prerender: { outputPath: "/index.html" } } } : {}),
  },
});
