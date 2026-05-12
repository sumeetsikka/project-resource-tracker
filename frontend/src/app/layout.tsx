"use client";
import "./globals.css";
import { useState, useEffect } from "react";
import Sidebar from "@/components/Sidebar";

export default function RootLayout({children}: {children: React.ReactNode}) {
  const [dark, setDark] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem("theme");
    if (saved === "light") setDark(false);
  }, []);

  const toggleTheme = () => {
    setDark(d => {
      localStorage.setItem("theme", d ? "light" : "dark");
      return !d;
    });
  };

  return (
    <html lang="en" className={dark ? "dark" : "light"}>
      <head><title>Project Resource Tracker</title></head>
      <body className={`min-h-screen ${dark ? "bg-slate-950 text-slate-100" : "bg-gray-50 text-slate-900"}`}>
        <div className="flex h-screen overflow-hidden">
          {/* Mobile overlay */}
          {sidebarOpen && (
            <div
              className="fixed inset-0 bg-black/50 z-20 lg:hidden"
              onClick={() => setSidebarOpen(false)}
            />
          )}

          <Sidebar
            open={sidebarOpen}
            onClose={() => setSidebarOpen(false)}
            dark={dark}
            onToggleTheme={toggleTheme}
          />

          <div className="flex-1 flex flex-col overflow-hidden">
            {/* Mobile header */}
            <div className="lg:hidden flex items-center h-14 px-4 border-b border-white/10">
              <button
                onClick={() => setSidebarOpen(true)}
                className="p-2 rounded-lg hover:bg-white/10"
              >
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                </svg>
              </button>
              <span className="ml-3 font-semibold">Resource Tracker</span>
            </div>
            <main className="flex-1 overflow-y-auto p-4 lg:p-6">{children}</main>
          </div>
        </div>
      </body>
    </html>
  );
}
