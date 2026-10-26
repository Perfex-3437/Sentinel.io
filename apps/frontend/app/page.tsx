"use client";

import { useState } from "react";
import Link from "next/link";
import { supabase } from "@/lib/supabase";

const featureCards = [
  { label: "Active monitors", value: "142" },
  { label: "Open incidents", value: "07" },
  { label: "Risk score", value: "92/100" },
  { label: "Coverage", value: "24/7" },
];

export default function HomePage() {
  const [signingIn, setSigningIn] = useState(false);

  const handleGitHubSignIn = async () => {
    if (!supabase) {
      window.alert("Configure NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY before signing in.");
      return;
    }

    setSigningIn(true);
    try {
      const { error } = await supabase.auth.signInWithOAuth({
        provider: "github",
        options: {
          redirectTo: `${window.location.origin}/dashboard`,
        },
      });

      if (error) {
        throw error;
      }
    } catch (error) {
      console.error(error);
      window.alert("Unable to sign in with GitHub right now.");
      setSigningIn(false);
    }
  };

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <div className="mx-auto max-w-7xl px-6 py-10">
        <header className="mb-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-500/15 text-lg font-bold text-emerald-400 ring-1 ring-emerald-400/40">
              S
            </div>
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-slate-400">Security platform</p>
              <h1 className="text-xl font-semibold text-white">Sentinel.io</h1>
            </div>
          </div>
          <Link
            href="/dashboard"
            className="rounded-full border border-slate-700 bg-slate-900 px-4 py-2 text-sm font-medium text-slate-200 transition hover:border-emerald-500/60 hover:text-white"
          >
            Open dashboard
          </Link>
        </header>

        <section className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr] lg:items-center">
          <div>
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              Real-time leak intelligence 
            </div>
            <h2 className="max-w-xl text-5xl font-bold tracking-tight text-white">
              Find public exposure before it becomes a breach.
            </h2>
            <p className="mt-6 max-w-lg text-lg leading-8 text-slate-300">
              Monitor suspicious domains, public artifacts, and subscription health from one dark-mode security dashboard built for operators and founders.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              <button
                type="button"
                onClick={handleGitHubSignIn}
                disabled={signingIn}
                className="rounded-lg bg-emerald-500 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {signingIn ? "Connecting..." : "Sign in with GitHub"}
              </button>
              <Link href="/dashboard" className="rounded-lg border border-slate-700 px-5 py-3 text-sm font-semibold text-slate-200 transition hover:border-slate-500 hover:text-white">
                View dashboard
              </Link>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-6 shadow-2xl shadow-emerald-950/20">
            <div className="mb-5 flex items-center justify-between text-xs uppercase tracking-[0.2em] text-slate-400">
              <span>Threat overview</span>
              <span className="rounded-full border border-emerald-500/40 px-2 py-1 text-emerald-300">Live</span>
            </div>

            <div className="space-y-4">
              {featureCards.map((card) => (
                <div key={card.label} className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-3">
                  <span className="text-sm text-slate-300">{card.label}</span>
                  <span className="text-lg font-semibold text-white">{card.value}</span>
                </div>
              ))}
            </div>

            <div className="mt-6 rounded-xl border border-red-500/30 bg-red-500/10 p-4">
              <p className="text-xs uppercase tracking-[0.2em] text-red-300">Escalation</p>
              <p className="mt-2 text-sm text-slate-200">
                Domain leak pattern detected in public metadata for <span className="font-semibold text-white">api.example.com</span>
              </p>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
