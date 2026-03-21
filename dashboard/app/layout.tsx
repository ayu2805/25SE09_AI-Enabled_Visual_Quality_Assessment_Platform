import type { Metadata } from "next";
import { Inter, Outfit } from "next/font/google";
import "./globals.css";
import { Sidebar } from "@/components/Sidebar";
import { Header } from "@/components/Header";

const fontSans = Inter({
  variable: "--font-sans",
  subsets: ["latin"],
});

const fontDisplay = Outfit({
  variable: "--font-display",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "25SE09",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body
        className={`${fontSans.variable} ${fontDisplay.variable} font-sans antialiased text-neutral-200 bg-neutral-950 flex h-screen overflow-hidden selection:bg-indigo-500/30 selection:text-indigo-200`}
      >
        <Sidebar />
        <div className="flex-1 flex flex-col h-full relative overflow-hidden bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-neutral-900/40 via-neutral-950 to-neutral-950">
          <Header />
          <main className="flex-1 overflow-y-auto w-full relative z-0 scroll-smooth">
            <div className="p-8 max-w-[1600px] mx-auto min-h-full flex flex-col relative w-full">
              {children}
            </div>
          </main>
        </div>
      </body>
    </html>
  );
}
