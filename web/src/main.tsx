import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "react-router";
import "@fontsource-variable/quicksand";
import "@fontsource-variable/nunito";
import "@fontsource/jetbrains-mono/400.css";
import "./index.css";
import { router } from "./App.tsx";
import { setMockHandler } from "./api.ts";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: true, staleTime: 2_000 } },
});

/**
 * Dev only, and only when asked for (VITE_MOCK=1 or ?mock in the address): fake
 * fixture data for working on the UI without the Python server. Bloom never falls
 * back to fake data on its own: real progress always comes from the server. To see
 * every project with fake progress in the real app, use Settings -> Preview mode.
 */
async function maybeMock() {
  if (!import.meta.env.DEV) return;
  const use = import.meta.env.VITE_MOCK === "1" || new URLSearchParams(location.search).has("mock");
  if (use) {
    const { mockHandler } = await import("./mock.ts");
    setMockHandler(mockHandler);
    console.info("[bloom] mock mode: using fixture data (add ?mock=fresh|mid|comeback|nearly to reset)");
  }
}

void maybeMock().then(() => {
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </StrictMode>,
  );
});
