"use client";

import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";

type Workspace = { id: string; name: string; role: string };
type Deployment = { gateway_alias: string; enabled: boolean; context_tokens: number | null };
type Step = { role_id: string; output: string; model_alias: string };
type Recent = { id: string; model_alias: string; created_at: string };
type Job = {
  id: string;
  status: "queued" | "running" | "succeeded" | "failed" | "interrupted" | "cancelled";
  detail: string | null;
  created_at: string;
};
type Run = { id: string; steps: Step[] };
type Props = {
  request: (path: string, options?: RequestInit) => Promise<Response>;
  subject: string;
  ollamaEnabled: boolean;
};

const inputStyle = "w-full rounded-lg border border-slate-300 bg-transparent px-3 py-2 text-sm dark:border-slate-700";

export function WorkspacePanel({ request, subject, ollamaEnabled }: Props) {
  const [workspaces, setWorkspaces] = useState<Workspace[] | null>(null);
  const [workspaceId, setWorkspaceId] = useState("");
  const [deployments, setDeployments] = useState<Deployment[]>([]);
  const [model, setModel] = useState<"mock" | "ollama">("mock");
  const [task, setTask] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [recent, setRecent] = useState<Recent[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [jobRefresh, setJobRefresh] = useState(0);
  const [cancelling, setCancelling] = useState<string | null>(null);
  const [jobLoadError, setJobLoadError] = useState(false);
  const [opening, setOpening] = useState(false);
  const [result, setResult] = useState<Run | null>(null);
  const pending = useRef<{ key: string; input: string } | null>(null);
  const inFlight = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    void (async () => {
      const response = await request("/api/v1/tenants", { signal: controller.signal });
      if (!response.ok) throw new Error("Could not load your workspaces.");
      const values: Workspace[] = await response.json();
      if (!controller.signal.aborted) {
        setWorkspaces(values);
        setWorkspaceId(values[0]?.id ?? "");
      }
    })().catch(() => {
      if (!controller.signal.aborted) setError("Could not load your workspaces.");
    });
    return () => controller.abort();
  }, [request]);

  useEffect(() => {
    if (!workspaceId) return;
    const controller = new AbortController();
    void (async () => {
      const response = await request(`/api/v1/tenants/${workspaceId}/models`, {
        signal: controller.signal,
      });
      if (!response.ok) throw new Error("Could not load workspace models.");
      const values: Deployment[] = await response.json();
      if (controller.signal.aborted) return;
      setDeployments(values);
      setModel(
        ollamaEnabled && values.some(
          value => value.enabled && value.gateway_alias === "aether-ollama" && value.context_tokens,
        ) ? "ollama" : "mock",
      );
    })().catch(() => {
      if (!controller.signal.aborted) setError("Could not load workspace models.");
    });
    return () => controller.abort();
  }, [request, workspaceId, ollamaEnabled]);

  useEffect(() => {
    if (!workspaceId) return;
    const controller = new AbortController();
    void (async () => {
      const response = await request(`/api/v1/tenants/${workspaceId}/mock-runs`, {
        signal: controller.signal,
      });
      if (!response.ok) throw new Error("Could not load recent runs.");
      const runs: Recent[] = await response.json();
      if (!controller.signal.aborted) setRecent(runs);
    })().catch(() => {
      if (!controller.signal.aborted) setError("Could not load recent runs.");
    });
    return () => controller.abort();
  }, [request, workspaceId, jobs]);

  useEffect(() => {
    if (!workspaceId) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function refresh() {
      try {
        const response = await request(`/api/v1/tenants/${workspaceId}/jobs`, {
          signal: controller.signal,
        });
        if (!response.ok) throw new Error("Could not load jobs.");
        const values: Job[] = await response.json();
        if (controller.signal.aborted) return;
        setJobLoadError(false);
        setJobs(previous => JSON.stringify(previous) === JSON.stringify(values) ? previous : values);
      } catch {
        if (!controller.signal.aborted) setJobLoadError(true);
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(() => void refresh(), 2000);
      }
    }
    void refresh();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [request, workspaceId, jobRefresh]);

  async function openRun(id: string) {
    if (inFlight.current) return;
    inFlight.current = true;
    setOpening(true);
    setError("");
    try {
      const response = await request(`/api/v1/tenants/${workspaceId}/mock-runs/${id}`);
      if (!response.ok) throw new Error("Could not open this run.");
      setResult(await response.json() as Run);
    } catch {
      setError("Could not open this run.");
    } finally {
      inFlight.current = false;
      setOpening(false);
    }
  }

  async function cancelJob(id: string) {
    if (inFlight.current) return;
    inFlight.current = true;
    setCancelling(id);
    setError("");
    try {
      const response = await request(`/api/v1/tenants/${workspaceId}/jobs/${id}/cancel`, {
        method: "POST",
      });
      if (response.status === 409) {
        setError("This task has already left the queue.");
        return;
      }
      if (!response.ok) throw new Error("Could not cancel this task.");
      const job: Job = await response.json();
      setJobs(previous => previous.map(item => item.id === job.id ? job : item));
    } catch {
      setError("Could not cancel this task. Check its current status and try again if it is queued.");
    } finally {
      setJobRefresh(count => count + 1);
      inFlight.current = false;
      setCancelling(null);
    }
  }

  const hasMock = deployments.some(d => d.enabled && d.gateway_alias === "aether-mock" && d.context_tokens);
  const hasOllama = ollamaEnabled && deployments.some(
    d => d.enabled && d.gateway_alias === "aether-ollama" && d.context_tokens,
  );
  const ready = (model === "mock" ? hasMock : hasOllama)
    && workspaces?.find(workspace => workspace.id === workspaceId)?.role !== "viewer";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (inFlight.current || !ready || !task.trim()) return;
    inFlight.current = true;
    setBusy(true);
    setError("");
    setResult(null);
    const input = JSON.stringify({ task: task.trim(), model });
    const fingerprint = `${workspaceId}:${input}`;
    if (pending.current?.input !== fingerprint) {
      pending.current = { key: crypto.randomUUID(), input: fingerprint };
    }

    try {
      const response = await request(`/api/v1/tenants/${workspaceId}/jobs`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "Idempotency-Key": pending.current.key },
        body: input,
      });
      if (!response.ok) {
        const payload: { detail?: unknown } = await response.json().catch(() => ({}));
        if (response.status < 500) pending.current = null;
        setError(typeof payload.detail === "string" ? payload.detail : "Could not submit the task.");
        return;
      }
      const job: Job = await response.json();
      setJobs(previous => [job, ...previous.filter(item => item.id !== job.id)].slice(0, 20));
      setJobRefresh(count => count + 1);
      setTask("");
      pending.current = null;
    } catch {
      setError("The connection was interrupted. Submit the same task again to recover its run ID.");
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  }

  return (
    <section className="mb-6 rounded-xl border border-slate-200 bg-white p-5 sm:p-6 dark:border-slate-800 dark:bg-slate-900">
      <h2 className="text-xl font-semibold">Workspace</h2>
      {workspaces === null && !error && <p role="status" className="mt-3 text-sm">Loading workspaces…</p>}
      {workspaces?.length === 0 && (
        <div className="mt-4 space-y-3 text-sm">
          <p>Create a local workspace for your signed-in account. Run this from the project directory.</p>
          <pre className="overflow-auto rounded-lg bg-slate-100 p-3 dark:bg-slate-950">
            <code>{`make workspace-init SUBJECT='${subject.replaceAll("'", "'\\''")}'`}</code>
          </pre>
          <p>Reload this page, then sign in again to open the workspace.</p>
        </div>
      )}
      {!!workspaces?.length && (
        <form className="mt-4 space-y-4" onSubmit={event => void submit(event)}>
          <fieldset disabled={busy || opening || cancelling !== null} className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="space-y-1 text-sm">
                <span>Workspace</span>
                <select className={inputStyle} value={workspaceId} onChange={event => {
                  setWorkspaceId(event.target.value);
                  setDeployments([]);
                  setRecent([]);
                  setJobs([]);
                  setJobLoadError(false);
                  setResult(null);
                  setError("");
                }}>
                  {workspaces.map(workspace => (
                    <option key={workspace.id} value={workspace.id}>{workspace.name}</option>
                  ))}
                </select>
              </label>
              <label className="space-y-1 text-sm">
                <span>Model</span>
                <select className={inputStyle} value={model} onChange={event => {
                  setModel(event.target.value === "ollama" ? "ollama" : "mock");
                }}>
                  {!hasMock && !hasOllama && <option value="mock">No configured model</option>}
                  {hasOllama && <option value="ollama">Ollama · local inference</option>}
                  {hasMock && <option value="mock">Mock · workflow demo</option>}
                </select>
              </label>
            </div>
            <label className="block space-y-1 text-sm">
              <span>Task</span>
              <textarea className={inputStyle} rows={4} maxLength={2000} required value={task}
                onChange={event => setTask(event.target.value)}
                placeholder="Draft a concise checklist for backing up a local project." />
            </label>
            <button type="submit" disabled={!ready || !task.trim()}
              className="rounded-md bg-indigo-700 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-600 disabled:opacity-50">
              {busy ? "Submitting…" : "Run task"}
            </button>
          </fieldset>
        </form>
      )}
      {error && <p role="alert" className="mt-4 break-words text-sm text-red-700 dark:text-red-300">{error}</p>}
      {jobLoadError && <p role="status" className="mt-4 text-sm">Job status is temporarily unavailable. Retrying…</p>}
      {jobs.length > 0 && (
        <div className="mt-6 border-t border-slate-200 pt-4 dark:border-slate-800">
          <h3 className="font-semibold">Background tasks</h3>
          <ul className="mt-2 space-y-2">
            {jobs.map(job => (
              <li key={job.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-slate-50 p-3 text-sm dark:bg-slate-950">
                <div>
                  <span className="font-medium capitalize">{job.status}</span>
                  <span className="ml-2 text-xs text-slate-600 dark:text-slate-400">
                    {new Date(job.created_at).toLocaleString()} · {job.id.slice(0, 8)}
                  </span>
                  {job.detail && <p className="mt-1">{job.detail}</p>}
                </div>
                {job.status === "queued" && (
                  <button type="button" disabled={busy || opening || cancelling !== null}
                    className="rounded-md border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700"
                    onClick={() => void cancelJob(job.id)}>
                    {cancelling === job.id ? "Cancelling…" : "Cancel task"}
                  </button>
                )}
                {job.status === "succeeded" && (
                  <button type="button" disabled={busy || opening || cancelling !== null}
                    className="rounded-md border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700"
                    onClick={() => void openRun(job.id)}>Open result</button>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
      {recent.length > 0 && (
        <div className="mt-6 border-t border-slate-200 pt-4 dark:border-slate-800">
          <label className="block space-y-1 text-sm">
            <span>Recent runs</span>
            <select aria-label="Recent runs" className={inputStyle} disabled={busy || opening || cancelling !== null}
              value={recent.some(run => run.id === result?.id) ? result?.id : ""}
              onChange={event => {
                if (event.target.value) void openRun(event.target.value);
              }}>
              <option value="">Open a completed run</option>
              {recent.map(run => (
                <option key={run.id} value={run.id}>
                  {new Date(run.created_at).toLocaleString()} · {run.model_alias} · {run.id.slice(0, 8)}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}
      {result && (
        <div className="mt-6 space-y-4 border-t border-slate-200 pt-5 dark:border-slate-800">
          <div>
            <h3 className="font-semibold">Run result</h3>
            <p className="mt-1 break-all font-mono text-xs text-slate-600 dark:text-slate-400">{result.id}</p>
          </div>
          <ol className="space-y-3">
            {result.steps.map((step, index) => (
              <li key={step.role_id} className="rounded-lg bg-slate-50 p-4 dark:bg-slate-950">
                <span className="font-medium capitalize">{index + 1}. {step.role_id}</span>
                <span className="ml-2 text-xs text-slate-600 dark:text-slate-400">{step.model_alias}</span>
                <p className="mt-2 whitespace-pre-wrap break-words text-sm leading-6">{step.output}</p>
              </li>
            ))}
          </ol>
        </div>
      )}
    </section>
  );
}
