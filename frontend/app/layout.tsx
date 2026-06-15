import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { QueryProvider } from "@/lib/query-provider";
import { Header } from "@/components/Header";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "CricSim — Real-Time IPL Win Probability Engine",
  description:
    "Monte Carlo simulation engine powered by real IPL ball-by-ball data. Enter your match state and get an instant win probability prediction.",
  keywords: ["IPL", "cricket", "win probability", "simulation", "Monte Carlo"],
  openGraph: {
    title: "CricSim — IPL Win Probability Engine",
    description: "Real-time IPL win probability powered by 10,000 Monte Carlo simulations.",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.variable} font-sans antialiased bg-background text-foreground min-h-screen`}>
        <QueryProvider>
          <Header />
          <main id="main-content" className="max-w-6xl mx-auto px-4 sm:px-6 py-8 sm:py-12">
            {children}
          </main>
          <footer className="border-t border-white/5 mt-16 py-6 text-center text-xs text-slate-600">
            CricSim © {new Date().getFullYear()} — Powered by real IPL data &amp; Monte Carlo simulation
          </footer>
        </QueryProvider>
      </body>
    </html>
  );
}
