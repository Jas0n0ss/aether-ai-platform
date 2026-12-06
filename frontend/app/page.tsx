import { connection } from "next/server";
import { IdentityPanel } from "./identity-panel";
import { Diagnostics } from "./diagnostics";

export default async function Home() {
  await connection();
  const identityUrl = process.env.AETHER_WEB_IDENTITY_URL;
  return (
    <main className="mx-auto max-w-3xl px-6 py-16">
      <header className="mb-10">
        <h1 className="text-3xl font-semibold tracking-tight">Aether AI Platform</h1>
        <p className="mt-3 text-slate-600 dark:text-slate-400">
          Run a task through Planner, Executor, and Reviewer.
        </p>
      </header>
      {identityUrl && <IdentityPanel identityUrl={identityUrl} ollamaEnabled={process.env.AETHER_WEB_OLLAMA === "1"} />}
      <Diagnostics />
    </main>
  );
}
