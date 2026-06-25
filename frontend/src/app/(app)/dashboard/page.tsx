"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, Credits, Experience, Generation } from "@/lib/api";
import { Badge, Button, Card, CardHeader, EmptyState, Spinner } from "@/components/ui";

export default function DashboardPage() {
  const [credits, setCredits] = useState<Credits | null>(null);
  const [experiences, setExperiences] = useState<Experience[]>([]);
  const [generations, setGenerations] = useState<Generation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.credits(), api.listExperiences(), api.listGenerations()])
      .then(([c, e, g]) => {
        setCredits(c);
        setExperiences(e);
        setGenerations(g);
      })
      .finally(() => setLoading(false));
  }, []);

  const verified = experiences.filter((e) => e.verification_status === "verified").length;

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-slate-400">
        <Spinner className="h-6 w-6" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Dashboard</h1>
          <p className="mt-1 text-sm text-slate-500">Your career knowledge base and recent applications.</p>
        </div>
        <Link href="/apply">
          <Button>New application</Button>
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Available credits" value={credits?.available ?? 0} href="/billing" />
        <Stat label="Verified experience" value={verified} href="/profile" />
        <Stat label="Applications" value={generations.length} />
      </div>

      <Card>
        <CardHeader
          title="Recent applications"
          description="Each one is tailored to a specific job from your verified evidence."
          action={
            <Link href="/apply">
              <Button size="sm" variant="secondary">
                Generate
              </Button>
            </Link>
          }
        />
        {generations.length === 0 ? (
          <div className="p-5">
            <EmptyState
              title="No applications yet"
              description="Paste a job description and generate a tailored résumé and cover letter."
              action={
                <Link href="/apply">
                  <Button size="sm">Create your first</Button>
                </Link>
              }
            />
          </div>
        ) : (
          <ul className="divide-y divide-slate-100">
            {generations.map((g) => (
              <li key={g.id}>
                <Link
                  href={`/applications/${g.id}`}
                  className="flex items-center justify-between px-5 py-3.5 hover:bg-slate-50"
                >
                  <div>
                    <p className="text-sm font-medium text-slate-900 capitalize">{g.doc_type.replace("_", " ")}</p>
                    <p className="text-xs text-slate-500">Status: {g.status}</p>
                  </div>
                  <div className="flex items-center gap-3">
                    {g.ats_score != null && <Badge tone="success">ATS {Math.round(g.ats_score)}</Badge>}
                    <span className="text-slate-300">→</span>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Card>

      {verified === 0 && (
        <Card>
          <div className="flex flex-col items-start gap-3 p-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm font-medium text-slate-900">Build your knowledge base first</p>
              <p className="mt-0.5 text-sm text-slate-500">
                Add and confirm your work experience so the agent has verified evidence to write from.
              </p>
            </div>
            <Link href="/profile">
              <Button variant="secondary" size="sm">
                Go to profile
              </Button>
            </Link>
          </div>
        </Card>
      )}
    </div>
  );
}

function Stat({ label, value, href }: { label: string; value: number; href?: string }) {
  const body = (
    <Card className="px-5 py-4">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
    </Card>
  );
  return href ? <Link href={href}>{body}</Link> : body;
}
