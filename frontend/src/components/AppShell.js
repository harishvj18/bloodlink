"use client";

import Disclaimer from "@/components/Disclaimer";
import AuthGate from "@/components/AuthGate";
import Sidebar from "@/components/Sidebar";
import NotificationBell from "@/components/NotificationBell";
import LanguageSwitcher from "@/components/LanguageSwitcher";

export default function AppShell({ role, items, children }) {
  return (
    <AuthGate role={role}>
      <div className="min-h-screen bg-[#F8FAFC]">
        <Sidebar items={items} />
        <div className="lg:pl-64">
          <div className="hidden items-center justify-end gap-3 border-b border-slate-200/80 bg-white/80 px-8 py-3 backdrop-blur lg:flex">
            <LanguageSwitcher />
            <NotificationBell />
          </div>
          <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6 lg:px-8">
            {children}
            <Disclaimer className="mt-10" />
          </div>
        </div>
      </div>
    </AuthGate>
  );
}
