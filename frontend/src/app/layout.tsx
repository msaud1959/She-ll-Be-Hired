import type { Metadata } from "next";
import "@/styles/globals.css";

export const metadata: Metadata = {
  title: "She'll Be Hired — AI career-application agent",
  description:
    "Tailored, evidence-based, ATS-friendly résumés and cover letters from your verified career history. One strong application per job.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="font-sans">{children}</body>
    </html>
  );
}
