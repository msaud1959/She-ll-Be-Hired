import { AppShell } from "@/components/AppShell";

// Shared shell for all authenticated routes (route group — no URL segment).
export default function AppGroupLayout({ children }: { children: React.ReactNode }) {
  return <AppShell>{children}</AppShell>;
}
