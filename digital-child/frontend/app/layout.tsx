import "./globals.css";
import type { ReactNode } from "react";

export const metadata = {
  title: "Digital Child",
  description: "Dashboard de l'organisme apprenant",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="fr">
      <body className="bg-slate-950 text-slate-100 min-h-screen">{children}</body>
    </html>
  );
}
