"use client";

import Keycloak from "keycloak-js";
import { useEffect, useRef, useState } from "react";

type Session = { client: Keycloak; ready: Promise<boolean> };

export function IdentityPanel({ identityUrl }: { identityUrl: string }) {
  const session = useRef<Session | null>(null);
  const [state, setState] = useState<"loading" | "signed-out" | "signed-in" | "error">("loading");

  useEffect(() => {
    let active = true;
    if (!session.current) {
      const client = new Keycloak({ url: identityUrl, realm: "aether", clientId: "aether-web" });
      session.current = {
        client,
        ready: client.init({ pkceMethod: "S256", checkLoginIframe: false }),
      };
    }
    const { client, ready } = session.current;

    async function verifySession() {
      if (!(await ready)) {
        if (active) setState("signed-out");
        return;
      }
      await client.updateToken(30);
      const response = await fetch("/api/v1/me", {
        headers: { Authorization: `Bearer ${client.token}` },
        cache: "no-store",
      });
      if (!response.ok) throw new Error("Identity verification failed");
      if (active) setState("signed-in");
    }

    void verifySession().catch(() => {
      if (active) setState("error");
    });
    client.onTokenExpired = () => {
      void client.updateToken(30).catch(() => {
        client.clearToken();
        if (active) setState("signed-out");
      });
    };
    return () => {
      active = false;
      client.onTokenExpired = undefined;
    };
  }, [identityUrl]);

  async function changeSession() {
    const client = session.current?.client;
    if (!client) return;
    const redirectUri = new URL("/", window.location.origin).href;
    try {
      if (client.authenticated) await client.logout({ redirectUri });
      else await client.login({ redirectUri });
    } catch {
      setState("error");
    }
  }

  return (
    <section className="mb-5 flex items-center justify-between gap-4 rounded-xl border border-slate-200 p-4 dark:border-slate-800">
      <p role="status" className="text-sm">
        {state === "signed-in" ? "Signed in" :
          state === "loading" ? "Checking sign-in…" :
          state === "error" ? "Sign-in could not be verified." : "Signed out"}
      </p>
      {state !== "loading" && (
        <button type="button" onClick={() => void changeSession()}
          className="rounded-md border border-slate-400 px-3 py-1.5 text-sm">
          {state === "signed-in" ? "Sign out" : "Sign in"}
        </button>
      )}
    </section>
  );
}
