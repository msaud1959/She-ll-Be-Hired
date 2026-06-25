"use client";

import { useEffect, useRef, useState } from "react";
import { api, ApiError, Experience, Profile } from "@/lib/api";
import {
  Alert,
  Badge,
  Button,
  Card,
  CardHeader,
  EmptyState,
  Field,
  Input,
  Spinner,
  Textarea,
} from "@/components/ui";

export default function ProfilePage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [experiences, setExperiences] = useState<Experience[]>([]);
  const [loading, setLoading] = useState(true);

  async function load() {
    const [p, e] = await Promise.all([api.getProfile(), api.listExperiences()]);
    setProfile(p);
    setExperiences(e);
  }
  useEffect(() => {
    load().finally(() => setLoading(false));
  }, []);

  if (loading || !profile) {
    return (
      <div className="flex justify-center py-20 text-slate-400">
        <Spinner className="h-6 w-6" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Profile</h1>
        <p className="mt-1 text-sm text-slate-500">
          Your verified career knowledge base. Only <span className="font-medium text-slate-700">confirmed</span> evidence
          is used to write applications.
        </p>
      </div>

      <ProfileCard profile={profile} onSaved={setProfile} />
      <ResumeCard />
      <ExperienceSection experiences={experiences} onChange={load} />
    </div>
  );
}

function ProfileCard({ profile, onSaved }: { profile: Profile; onSaved: (p: Profile) => void }) {
  const [form, setForm] = useState(profile);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  async function save() {
    setSaving(true);
    setSaved(false);
    try {
      const updated = await api.updateProfile({
        full_name: form.full_name,
        headline: form.headline,
        location: form.location,
        phone: form.phone,
        summary: form.summary,
      });
      onSaved(updated);
      setSaved(true);
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card>
      <CardHeader title="Basics" description="Contact details and a short professional summary." />
      <div className="grid gap-4 p-5 sm:grid-cols-2">
        <Field label="Full name">
          <Input value={form.full_name ?? ""} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
        </Field>
        <Field label="Headline">
          <Input
            value={form.headline ?? ""}
            placeholder="e.g. Backend Engineer"
            onChange={(e) => setForm({ ...form, headline: e.target.value })}
          />
        </Field>
        <Field label="Location">
          <Input value={form.location ?? ""} onChange={(e) => setForm({ ...form, location: e.target.value })} />
        </Field>
        <Field label="Phone">
          <Input value={form.phone ?? ""} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
        </Field>
        <div className="sm:col-span-2">
          <Field label="Summary">
            <Textarea
              rows={3}
              value={form.summary ?? ""}
              placeholder="A line or two about your background."
              onChange={(e) => setForm({ ...form, summary: e.target.value })}
            />
          </Field>
        </div>
      </div>
      <div className="flex items-center justify-end gap-3 border-t border-slate-100 px-5 py-3">
        {saved && <span className="text-sm text-emerald-600">Saved</span>}
        <Button size="sm" loading={saving} onClick={save}>
          Save changes
        </Button>
      </div>
    </Card>
  );
}

function ResumeCard() {
  const fileRef = useRef<HTMLInputElement>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setError(null);
    setStatus(null);
    try {
      const r = await api.uploadResume(file);
      setStatus(`Parsed “${r.filename}” — review the extracted details and confirm your experience below.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed");
    } finally {
      setBusy(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  return (
    <Card>
      <CardHeader title="Résumé" description="Upload a PDF, DOCX, or TXT to pre-fill your profile (optional)." />
      <div className="space-y-3 p-5">
        <input
          ref={fileRef}
          type="file"
          accept=".pdf,.docx,.txt"
          onChange={onUpload}
          className="block w-full text-sm text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-slate-100 file:px-4 file:py-2 file:text-sm file:font-medium file:text-slate-700 hover:file:bg-slate-200"
        />
        {busy && (
          <p className="flex items-center gap-2 text-sm text-slate-500">
            <Spinner className="h-4 w-4" /> Parsing…
          </p>
        )}
        {status && <Alert tone="info">{status}</Alert>}
        {error && <Alert>{error}</Alert>}
      </div>
    </Card>
  );
}

function ExperienceSection({ experiences, onChange }: { experiences: Experience[]; onChange: () => Promise<void> }) {
  const [adding, setAdding] = useState(false);

  return (
    <Card>
      <CardHeader
        title="Work experience"
        description="Add roles, then confirm them to make them usable evidence."
        action={
          <Button size="sm" variant="secondary" onClick={() => setAdding((v) => !v)}>
            {adding ? "Cancel" : "Add role"}
          </Button>
        }
      />
      {adding && <AddExperienceForm onDone={async () => { setAdding(false); await onChange(); }} />}

      {experiences.length === 0 && !adding ? (
        <div className="p-5">
          <EmptyState title="No experience yet" description="Add your first role to start building evidence." />
        </div>
      ) : (
        <ul className="divide-y divide-slate-100">
          {experiences.map((exp) => (
            <ExperienceRow key={exp.id} exp={exp} onChange={onChange} />
          ))}
        </ul>
      )}
    </Card>
  );
}

function ExperienceRow({ exp, onChange }: { exp: Experience; onChange: () => Promise<void> }) {
  const [busy, setBusy] = useState(false);
  const verified = exp.verification_status === "verified";

  async function act(fn: () => Promise<unknown>) {
    setBusy(true);
    try {
      await fn();
      await onChange();
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="flex items-start justify-between gap-4 px-5 py-4">
      <div>
        <div className="flex items-center gap-2">
          <p className="text-sm font-medium text-slate-900">
            {exp.role_title}
            {exp.company ? ` · ${exp.company}` : ""}
          </p>
          <Badge tone={verified ? "success" : "warning"}>{verified ? "Verified" : "Unconfirmed"}</Badge>
        </div>
        {exp.summary && <p className="mt-1 max-w-xl text-sm text-slate-500">{exp.summary}</p>}
      </div>
      <div className="flex shrink-0 items-center gap-2">
        {!verified && (
          <Button size="sm" loading={busy} onClick={() => act(() => api.confirmExperience(exp.id))}>
            Confirm
          </Button>
        )}
        <Button size="sm" variant="danger" disabled={busy} onClick={() => act(() => api.deleteExperience(exp.id))}>
          Delete
        </Button>
      </div>
    </li>
  );
}

function AddExperienceForm({ onDone }: { onDone: () => Promise<void> }) {
  const [form, setForm] = useState({ role_title: "", company: "", location: "", industry: "", summary: "", is_current: false });
  const [busy, setBusy] = useState(false);

  async function submit() {
    if (!form.role_title.trim()) return;
    setBusy(true);
    try {
      await api.createExperience(form);
      await onDone();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-4 border-b border-slate-100 bg-slate-50/50 p-5 sm:grid-cols-2">
      <Field label="Role title">
        <Input value={form.role_title} onChange={(e) => setForm({ ...form, role_title: e.target.value })} />
      </Field>
      <Field label="Company">
        <Input value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} />
      </Field>
      <Field label="Location">
        <Input value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
      </Field>
      <Field label="Industry">
        <Input value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} />
      </Field>
      <div className="sm:col-span-2">
        <Field label="What did you do?" hint="The agent uses this as evidence — keep it factual.">
          <Textarea rows={3} value={form.summary} onChange={(e) => setForm({ ...form, summary: e.target.value })} />
        </Field>
      </div>
      <div className="flex items-center justify-between sm:col-span-2">
        <label className="flex items-center gap-2 text-sm text-slate-600">
          <input type="checkbox" checked={form.is_current} onChange={(e) => setForm({ ...form, is_current: e.target.checked })} />
          I currently work here
        </label>
        <Button size="sm" loading={busy} onClick={submit}>
          Add role
        </Button>
      </div>
    </div>
  );
}
