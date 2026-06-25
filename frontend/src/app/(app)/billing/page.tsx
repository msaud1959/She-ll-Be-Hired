"use client";

import { useEffect, useState } from "react";
import { api, Credits } from "@/lib/api";
import { Badge, Button, Card, CardHeader, Spinner } from "@/components/ui";

export default function BillingPage() {
  const [credits, setCredits] = useState<Credits | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.credits().then(setCredits).finally(() => setLoading(false));
  }, []);

  if (loading || !credits) {
    return (
      <div className="flex justify-center py-20 text-slate-400">
        <Spinner className="h-6 w-6" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Billing</h1>
        <p className="mt-1 text-sm text-slate-500">A credit is used per generated output. Failed generations never cost a credit.</p>
      </div>

      <Card>
        <CardHeader title="Your balance" />
        <div className="grid gap-4 p-5 sm:grid-cols-3">
          <Metric label="Available" value={credits.available} />
          <Metric label="Reserved" value={credits.reserved} />
          <Metric label="Monthly allowance" value={credits.monthly_allowance} />
        </div>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2">
        <PlanCard
          name="Pay as you go"
          price="A$2"
          unit="per generation"
          features={["No commitment", "All output types", "Version history"]}
          cta="Buy credits"
        />
        <PlanCard
          name="Pro"
          price="A$20"
          unit="per month"
          highlight
          features={["50 credits / month", "Priority rendering", "All output types", "Version history"]}
          cta="Upgrade to Pro"
        />
      </div>

      <p className="text-center text-xs text-slate-400">
        Checkout is processed securely by Stripe. Connect a Stripe account to enable live payments.
      </p>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <p className="text-sm text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
    </div>
  );
}

function PlanCard({
  name,
  price,
  unit,
  features,
  cta,
  highlight,
}: {
  name: string;
  price: string;
  unit: string;
  features: string[];
  cta: string;
  highlight?: boolean;
}) {
  return (
    <Card className={highlight ? "ring-1 ring-primary" : undefined}>
      <div className="p-5">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-900">{name}</h3>
          {highlight && <Badge tone="primary">Popular</Badge>}
        </div>
        <p className="mt-3">
          <span className="text-3xl font-semibold text-slate-900">{price}</span>{" "}
          <span className="text-sm text-slate-500">{unit}</span>
        </p>
        <ul className="mt-4 space-y-2 text-sm text-slate-600">
          {features.map((f) => (
            <li key={f} className="flex items-center gap-2">
              <span className="text-primary">✓</span>
              {f}
            </li>
          ))}
        </ul>
        <Button className="mt-5 w-full" variant={highlight ? "primary" : "secondary"} disabled title="Connect Stripe to enable">
          {cta}
        </Button>
      </div>
    </Card>
  );
}
