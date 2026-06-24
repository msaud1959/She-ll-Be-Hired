"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, getToken, clearToken, ApiError, Credits, Template, Generation } from "@/lib/api";

export default function Dashboard() {
  const router = useRouter();
  const [credits, setCredits] = useState<Credits | null>(null);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [generations, setGenerations] = useState<Generation[]>([]);
  const [jobText, setJobText] = useState("");
  const [templateKey, setTemplateKey] = useState("classic");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    void refresh();
  }, [router]);

  async function refresh() {
    try {
      const [c, t, g] = await Promise.all([api.credits(), api.templates(), api.listGenerations()]);
      setCredits(c);
      setTemplates(t);
      if (t.length && !t.some((x) => x.key === templateKey)) setTemplateKey(t[0].key);
      setGenerations(g);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearToken();
        router.push("/login");
      } else {
        setError(err instanceof Error ? err.message : "Failed to load");
      }
    }
  }

  async function generate() {
    setBusy(true);
    setError(null);
    try {
      const job = await api.createJob(jobText);
      await api.generate(job.id, templateKey, true);
      setJobText("");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-4xl px-6 py-10">
      <header className="flex items-center justify-between">
        <span className="text-lg font-bold text-brand-ink">She&apos;ll Be Hired</span>
        <div className="flex items-center gap-4 text-sm">
          {credits && (
            <span className="rounded-full bg-brand/10 px-3 py-1 font-medium text-brand">
              {credits.available} credits
            </span>
          )}
          <button onClick={() => { clearToken(); router.push("/login"); }} className="text-slate-500 hover:text-slate-800">
            Log out
          </button>
        </div>
      </header>

      <section className="mt-8 rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="font-semibold text-brand-ink">Apply for a job</h2>
        <p className="mt-1 text-sm text-slate-500">
          Paste the job description. We&apos;ll analyse it, rank your relevant experience, and generate a tailored application.
        </p>
        <textarea
          value={jobText}
          onChange={(e) => setJobText(e.target.value)}
          rows={8}
          placeholder="Paste the job ad here…"
          className="mt-4 w-full rounded-md border border-slate-300 p-3 text-sm outline-none focus:border-brand focus:ring-1 focus:ring-brand"
        />
        <div className="mt-3 flex items-center gap-3">
          <select
            value={templateKey}
            onChange={(e) => setTemplateKey(e.target.value)}
            className="rounded-md border border-slate-300 px-3 py-2 text-sm"
          >
            {templates.map((t) => (
              <option key={t.key} value={t.key}>{t.name}</option>
            ))}
          </select>
          <button
            onClick={generate}
            disabled={busy || !jobText.trim()}
            className="rounded-md bg-brand px-5 py-2 text-sm font-semibold text-white hover:bg-brand-dark disabled:opacity-60"
          >
            {busy ? "Generating…" : "Generate application"}
          </button>
        </div>
        {error && <p className="mt-3 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      </section>

      <section className="mt-8">
        <h2 className="font-semibold text-brand-ink">Your applications</h2>
        <div className="mt-4 space-y-3">
          {generations.length === 0 && (
            <p className="text-sm text-slate-500">No applications yet — generate your first one above.</p>
          )}
          {generations.map((g) => (
            <div key={g.id} className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-4 py-3">
              <div>
                <p className="text-sm font-medium text-brand-ink">{g.doc_type}</p>
                <p className="text-xs text-slate-500">Status: {g.status}</p>
              </div>
              {g.ats_score != null && (
                <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
                  ATS {Math.round(g.ats_score)}
                </span>
              )}
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
