import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Providers } from "./providers";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Base MEV Inspector — MEV Detection for Base L2",
  description:
    "Real-time MEV detection and analysis for Base L2. Track sandwich attacks, frontrunning, and arbitrage.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className={inter.className}>
        <Providers>
          <div className="flex min-h-screen flex-col">
            <header className="border-b border-slate-800 bg-slate-900 px-6 py-4">
              <div className="mx-auto flex max-w-7xl items-center justify-between">
                <a href="/" className="flex items-center gap-2 text-xl font-bold text-white">
                  <span>🔍</span>
                  <span>Base MEV Inspector</span>
                </a>
                <nav className="flex gap-6 text-sm text-slate-400">
                  <a href="/" className="hover:text-white transition-colors">Live Feed</a>
                  <a href="/events" className="hover:text-white transition-colors">Events</a>
                  <a href="/stats" className="hover:text-white transition-colors">Stats</a>
                </nav>
              </div>
            </header>
            <main className="flex-1 px-6 py-8">
              <div className="mx-auto max-w-7xl">{children}</div>
            </main>
            <footer className="border-t border-slate-800 px-6 py-4 text-center text-xs text-slate-500">
              Base MEV Inspector — For monitoring purposes only. Not financial advice.
            </footer>
          </div>
        </Providers>
      </body>
    </html>
  );
}
