import Link from "next/link";

const STEPS = [
  ["Upload once", "Drop in your current résumé. We extract your full history — nothing is assumed."],
  ["Answer ~10 minutes", "Smart, role-aware questions build a verified career knowledge base."],
  ["Paste a job ad", "We analyse it and rank which of your real experience fits best."],
  ["Get a tailored application", "An ATS-friendly LaTeX résumé + cover letter — evidence-based, never fabricated."],
];

export default function Home() {
  return (
    <main className="mx-auto max-w-5xl px-6 py-16">
      <header className="flex items-center justify-between">
        <span className="text-xl font-bold text-brand-ink">She&apos;ll Be Hired</span>
        <nav className="flex gap-4 text-sm">
          <Link href="/login" className="text-slate-600 hover:text-brand">Log in</Link>
          <Link href="/login?mode=register" className="rounded-md bg-brand px-4 py-2 font-medium text-white hover:bg-brand-dark">
            Get started free
          </Link>
        </nav>
      </header>

      <section className="mt-20 text-center">
        <h1 className="mx-auto max-w-3xl text-4xl font-extrabold leading-tight text-brand-ink md:text-5xl">
          One strong application per job — not one generic résumé.
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-600">
          She&apos;ll Be Hired learns your real career history once, then writes a tailored,
          ATS-friendly résumé and cover letter for every job you apply to. Evidence-based,
          never fabricated.
        </p>
        <div className="mt-8 flex justify-center gap-4">
          <Link href="/login?mode=register" className="rounded-md bg-brand px-6 py-3 font-semibold text-white hover:bg-brand-dark">
            Build my career profile
          </Link>
          <Link href="/dashboard" className="rounded-md border border-slate-300 px-6 py-3 font-semibold text-slate-700 hover:border-brand">
            See the dashboard
          </Link>
        </div>
        <p className="mt-3 text-sm text-slate-500">Free trial: build your profile + 3 generations. No card required.</p>
      </section>

      <section className="mt-24 grid gap-6 md:grid-cols-4">
        {STEPS.map(([title, body], i) => (
          <div key={title} className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="mb-3 flex h-8 w-8 items-center justify-center rounded-full bg-brand/10 text-sm font-bold text-brand">
              {i + 1}
            </div>
            <h3 className="font-semibold text-brand-ink">{title}</h3>
            <p className="mt-2 text-sm text-slate-600">{body}</p>
          </div>
        ))}
      </section>

      <section className="mt-24 rounded-2xl bg-brand-ink px-8 py-12 text-center text-white">
        <h2 className="text-2xl font-bold">We never invent your experience.</h2>
        <p className="mx-auto mt-3 max-w-2xl text-slate-200">
          Every bullet traces back to evidence you confirmed. A validation gate blocks any
          claim or number the system wasn&apos;t given — so what you send is always truthfully yours.
        </p>
      </section>

      <footer className="mt-20 border-t border-slate-200 pt-8 text-center text-sm text-slate-500">
        © 2026 She&apos;ll Be Hired · Built to get real people into real jobs.
      </footer>
    </main>
  );
}
