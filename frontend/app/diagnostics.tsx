"use client";

import { QueryClient, QueryClientProvider, useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";

type Diagnostic = { model: string; content: string };

function PlatformChecks() {
  const ready = useQuery({
    queryKey: ["platform-readiness"],
    queryFn: async () => {
      const response = await fetch("/health/ready", { cache: "no-store" });
      if (!response.ok) throw new Error("Platform unavailable");
      return true;
    },
    retry: false,
    refetchInterval: 15_000,
  });

  const mock = useMutation({
    mutationFn: async (): Promise<Diagnostic> => {
      const response = await fetch("/api/v1/diagnostics/mock", { method: "POST" });
      if (!response.ok) throw new Error("The mock request failed. Check the gateway and retry.");
      return response.json();
    },
  });

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
      <h2 className="text-lg font-semibold">Platform diagnostics</h2>
      <p className="mt-2 text-sm" aria-live="polite">
        {ready.isPending ? "Checking readiness…" : ready.isSuccess ? "Platform ready" : "Platform unavailable"}
      </p>
      <button
        type="button"
        onClick={() => mock.mutate()}
        disabled={mock.isPending}
        className="mt-5 rounded-md bg-indigo-700 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-600 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-indigo-500 disabled:opacity-60"
      >
        {mock.isPending ? "Running…" : "Run mock request"}
      </button>
      {mock.data && <p className="mt-4 text-sm" role="status">{mock.data.content}</p>}
      {mock.error && <p className="mt-4 text-sm" role="alert">{mock.error.message}</p>}
    </section>
  );
}

export function Diagnostics() {
  const [client] = useState(() => new QueryClient());
  return (
    <QueryClientProvider client={client}>
      <PlatformChecks />
    </QueryClientProvider>
  );
}
