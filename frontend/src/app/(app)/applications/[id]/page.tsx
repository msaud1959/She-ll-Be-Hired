"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api, ApiError, Generation, VersionSummary } from "@/lib/api";
import { Alert, Badge, Button, Card, CardHeader, Spinner, Textarea, cn } from "@/components/ui";

export default function ApplicationDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [gen, setGen] = useState<Generation | null>(null);
  const [content, setContent] = useState<Record<string, any> | null>(null);
  const [versions, setVersions] = useState<VersionSummary[]>([]);
  const [tab, setTab] = useState<"resume" | "cover">("resume");
  const [loading, setLoading] = useState(true);

  async function load() {
    const [g, v, vs] = await Promise.all([api.getGeneration(id), api.currentVersion(id), api.listVersions(id)]);
    setGen(g);
    setContent(v.content);
    setVersions(vs);
  }
  useEffect(() => {
    load().finally(() => setLoading(false));
  }, [id]);

  if (loading || !gen || !content) {
    return (
      <div className="flex justify-center py-20 text-slate-400">
        <Spinner className="h-6 w-6" />
      </div>
    );
  }

  const cover = content._cover_letter as Record<string, any> | undefined;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Link href="/dashboard" className="text-sm text-slate-500 hover:text-slate-900">
            ← Back
          </Link>
          <h1 className="mt-1 text-xl font-semibold text-slate-900 capitalize">
            {gen.doc_type.replace("_", " ")}
          </h1>
        </div>
        {gen.ats_score != null && <Badge tone="success">ATS readiness {Math.round(gen.ats_score)}</Badge>}
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
        {/* Document */}
        <Card>
          <div className="flex gap-1 border-b border-slate-100 px-3 pt-3">
            <Tab active={tab === "resume"} onClick={() => setTab("resume")}>
              Résumé
            </Tab>
            {cover && (
              <Tab active={tab === "cover"} onClick={() => setTab("cover")}>
                Cover letter
              </Tab>
            )}
          </div>
          <div className="p-6">
            {tab === "resume" ? <ResumeView content={content} /> : <CoverView cover={cover} />}
          </div>
        </Card>

        {/* Sidebar: editor + meta */}
        <div className="space-y-6">
          <ChatEditor id={id} onApplied={load} />
          <Card>
            <CardHeader title="Version history" />
            <ul className="divide-y divide-slate-100">
              {versions.map((v) => (
                <li key={v.id} className="flex items-center justify-between px-5 py-3 text-sm">
                  <span className="text-slate-700">v{v.version_no}</span>
                  <span className="max-w-[180px] truncate text-slate-500">{v.change_summary}</span>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}

function Tab({ active, onClick, children }: { active: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "rounded-t-md px-4 py-2 text-sm font-medium",
        active ? "bg-white text-slate-900 border-b-2 border-primary" : "text-slate-500 hover:text-slate-800",
      )}
    >
      {children}
    </button>
  );
}

function ResumeView({ content }: { content: Record<string, any> }) {
  return (
    <article className="space-y-5 text-sm leading-relaxed text-slate-700">
      {content.summary && (
        <Section title="Summary">
          <p>{content.summary}</p>
        </Section>
      )}
      {Array.isArray(content.skills) && content.skills.length > 0 && (
        <Section title="Skills">
          <p>{content.skills.join(" · ")}</p>
        </Section>
      )}
      {Array.isArray(content.experience) && content.experience.length > 0 && (
        <Section title="Experience">
          <div className="space-y-4">
            {content.experience.map((exp: any, i: number) => (
              <div key={i}>
                <div className="flex items-baseline justify-between">
                  <p className="font-medium text-slate-900">
                    {exp.role_title}
                    {exp.company ? `, ${exp.company}` : ""}
                  </p>
                  <span className="text-xs text-slate-500">{exp.dates}</span>
                </div>
                <ul className="mt-1 list-disc space-y-1 pl-5">
                  {(exp.bullets ?? []).map((b: any, j: number) => (
                    <li key={j}>{b.text}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Section>
      )}
      {Array.isArray(content.projects) && content.projects.length > 0 && (
        <Section title="Projects">
          <div className="space-y-3">
            {content.projects.map((p: any, i: number) => (
              <div key={i}>
                <p className="font-medium text-slate-900">{p.name}</p>
                <ul className="mt-1 list-disc space-y-1 pl-5">
                  {(p.bullets ?? []).map((b: any, j: number) => (
                    <li key={j}>{b.text}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Section>
      )}
    </article>
  );
}

function CoverView({ cover }: { cover?: Record<string, any> }) {
  if (!cover) return <p className="text-sm text-slate-500">No cover letter for this application.</p>;
  const text = cover.plain_text as string | undefined;
  if (text) {
    return <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-700">{text}</pre>;
  }
  return (
    <div className="space-y-3 text-sm leading-relaxed text-slate-700">
      <p>{cover.greeting}</p>
      {(cover.paragraphs ?? []).map((p: string, i: number) => (
        <p key={i}>{p}</p>
      ))}
      <p>{cover.closing}</p>
      <p>{cover.signoff_name}</p>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">{title}</h3>
      {children}
    </section>
  );
}

const SUGGESTIONS = ["Make the summary shorter", "Make it fit one page", "Use another template"];

function ChatEditor({ id, onApplied }: { id: string; onApplied: () => Promise<void> }) {
  const [instruction, setInstruction] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [newInfo, setNewInfo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function apply(text: string) {
    if (!text.trim()) return;
    setBusy(true);
    setError(null);
    setResult(null);
    setNewInfo(null);
    try {
      const res = await api.chatEdit(id, text);
      setResult(res.change_summary);
      if (res.new_info_detected) setNewInfo(res.new_info_prompt);
      setInstruction("");
      await onApplied();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Edit failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader title="Edit with chat" description="Refine the document in plain language." />
      <div className="space-y-3 p-5">
        <Textarea
          rows={3}
          value={instruction}
          placeholder="e.g. Make the cover letter more confident"
          onChange={(e) => setInstruction(e.target.value)}
        />
        <div className="flex flex-wrap gap-2">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => apply(s)}
              disabled={busy}
              className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs text-slate-600 hover:border-slate-300 hover:bg-slate-50 disabled:opacity-50"
            >
              {s}
            </button>
          ))}
        </div>
        <Button className="w-full" loading={busy} disabled={!instruction.trim()} onClick={() => apply(instruction)}>
          Apply edit
        </Button>
        {result && <Alert tone="info">Updated: {result}</Alert>}
        {newInfo && (
          <Alert>
            {newInfo}{" "}
            <Link href="/profile" className="font-medium underline">
              Add it to your profile
            </Link>
            .
          </Alert>
        )}
        {error && <Alert>{error}</Alert>}
      </div>
    </Card>
  );
}
