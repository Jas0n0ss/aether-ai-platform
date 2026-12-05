import { Diagnostics } from "./diagnostics";

export default function Home() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-16">
      <header className="mb-10">
        <h1 className="text-3xl font-semibold tracking-tight">Aether AI Platform</h1>
        <p className="mt-3 text-slate-600 dark:text-slate-400">
          Check platform readiness and run a local model diagnostic.
        </p>
      </header>
      <Diagnostics />
    </main>
  );
}
