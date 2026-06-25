"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, ApiError, Experience, Template } from "@/lib/api";
import { Alert, Button, Card, CardHeader, Field, Input, Select, Spinner, Textarea } from "@/components/ui";
import Link from "next/link";

export default function ApplyPage() {
  const router = useRouter();
  const [templates, setTemplates] = useState<Template[]>([]);
  const [experiences, setExperiences] = useState<Experience[]>([]);
  const [jobText, setJobText] = useState("");
  const [company, setCompany] = useState("");
  const [templateKey, setTemplateKey] = useState("classic");
  const [coverLetter, setCoverLetter] = useState(true);
  const [step, setStep] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.templates(), api.listExperiences()])
      .then(([t, e]) => {
        setTemplates(t);
        if (t.length) setTemplateKey(t[0].key);
        setExperiences(e);
      })
      .finally(() => setLoading(false));
  }, []);

  const verified = experiences.filter((e) => e.verification_status === "verified").length;

  async function generate() {
    setError(null);
    try {
      setStep("Analysing the job description…");
      const job = await api.createJob(jobText, company || undefined);
      setStep("Matching your evidence and writing your application…");
      const gen = await api.generate(job.id, templateKey, coverLetter);
      router.push(`/applications/${gen.id}`);
    } catch (err) {
      setStep(null);
      setError(err instanceof ApiError ? err.message : "Generation failed");
    }
  }

  if (loading) {
    return (
      <div className="flex justify-center py-20 text-slate-400">
        <Spinner className="h-6 w-6" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">New application</h1>
        <p className="mt-1 text-sm text-slate-500">
          Paste a job description. We&apos;ll analyse it, rank your relevant evidence, and write a tailored application.
        </p>
      </div>

      {verified === 0 && (
        <Alert tone="info">
          You have no confirmed experience yet, so the résumé will be sparse.{" "}
          <Link href="/profile" className="font-medium text-primary underline">
            Add and confirm experience
          </Link>{" "}
          first for the best result.
        </Alert>
      )}

      <Card>
        <CardHeader title="Job description" />
        <div className="space-y-4 p-5">
          <Field label="Company (optional)">
            <Input value={company} placeholder="e.g. Atlassian" onChange={(e) => setCompany(e.target.value)} />
          </Field>
          <Field label="Job ad">
            <Textarea
              rows={12}
              value={jobText}
              placeholder="Paste the full job description here…"
              onChange={(e) => setJobText(e.target.value)}
            />
          </Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Template">
              <Select value={templateKey} onChange={(e) => setTemplateKey(e.target.value)} className="w-full">
                {templates.map((t) => (
                  <option key={t.key} value={t.key}>
                    {t.name}
                  </option>
                ))}
              </Select>
            </Field>
            <label className="flex items-end gap-2 pb-2.5 text-sm text-slate-600">
              <input type="checkbox" checked={coverLetter} onChange={(e) => setCoverLetter(e.target.checked)} />
              Include a cover letter
            </label>
          </div>
          {error && <Alert>{error}</Alert>}
        </div>
        <div className="flex items-center justify-between border-t border-slate-100 px-5 py-3">
          <span className="text-sm text-slate-500">{step ?? "Uses 1 credit on success."}</span>
          <Button loading={!!step} disabled={!jobText.trim()} onClick={generate}>
            Generate application
          </Button>
        </div>
      </Card>
    </div>
  );
}
