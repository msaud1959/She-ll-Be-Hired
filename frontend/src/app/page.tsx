import Link from "next/link";

const STEPS = [
  ["Upload once", "Add your résumé and confirm your real history. Nothing is assumed."],
  ["Answer briefly", "Smart, role-aware questions build a verified career knowledge base."],
  ["Paste a job ad", "We analyse it and rank which of your real experience fits best."],
  ["Get a tailored application", "An ATS-friendly résumé and cover letter — evidence-based, never fabricated."],
];

export default function Home() {
  return (
    <div className="min-h-screen bg-white">
      <header className="mx-auto flex h-16 max-w-5xl items-center justify-between px-6">
        <span className="text-sm font-semibold tracking-tight text-slate-900">She&apos;ll Be Hired</span>
        <nav className="flex items-center gap-2 text-sm">
          <Link href="/login" className="rounded-md px-3 py-2 text-slate-600 hover:text-slate-900">
            Log in
          </Link>
          <Link
            href="/login?mode=register"
            className="rounded-lg bg-primary px-4 py-2 font-medium text-white hover:bg-primary-hover"
          >
            Get started
          </Link>
        </nav>
      </header>

      <section className="mx-auto max-w-3xl px-6 pb-20 pt-20 text-center">
        <span className="inline-flex rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-600">
          Evidence-based · ATS-friendly · never fabricated
        </span>
        <h1 className="mt-6 text-4xl font-semibold tracking-tight text-slate-900 md:text-5xl">
          One strong application per job — not one generic résumé.
        </h1>
        <p className="mx-auto mt-5 max-w-xl text-lg text-slate-600">
          She&apos;ll Be Hired learns your real career history once, then writes a tailored, ATS-friendly résumé and cover
          letter for every job you apply to.
        </p>
        <div className="mt-8 flex justify-center gap-3">
          <Link
            href="/login?mode=register"
            className="rounded-lg bg-primary px-6 py-3 font-medium text-white hover:bg-primary-hover"
          >
            Build my career profile
          </Link>
          <Link
            href="/login"
            className="rounded-lg border border-slate-300 bg-white px-6 py-3 font-medium text-slate-700 hover:bg-slate-50"
          >
            Log in
          </Link>
        </div>
        <p className="mt-4 text-sm text-slate-500">Free trial — build your profile and generate 3 applications. No card required.</p>
      </section>

      <section className="border-t border-slate-100 bg-slate-50">
        <div className="mx-auto grid max-w-5xl gap-px overflow-hidden rounded-none bg-slate-200 px-0 md:grid-cols-4">
          {STEPS.map(([title, body], i) => (
            <div key={title} className="bg-slate-50 p-6">
              <div className="flex h-7 w-7 items-center justify-center rounded-full bg-primary-subtle text-sm font-semibold text-primary">
                {i + 1}
              </div>
              <h3 className="mt-3 text-sm font-semibold text-slate-900">{title}</h3>
              <p className="mt-1.5 text-sm text-slate-600">{body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-5xl px-6 py-20">
        <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-card">
          <h2 className="text-2xl font-semibold tracking-tight text-slate-900">We never invent your experience.</h2>
          <p className="mx-auto mt-3 max-w-2xl text-slate-600">
            Every bullet traces back to evidence you confirmed. A validation step blocks any claim or number the system
            wasn&apos;t given — so what you send is always truthfully yours.
          </p>
        </div>
      </section>

      <footer className="border-t border-slate-100">
        <div className="mx-auto max-w-5xl px-6 py-8 text-center text-sm text-slate-500">
          © 2026 She&apos;ll Be Hired · Built to get real people into real jobs.
        </div>
      </footer>
    </div>
  );
}
