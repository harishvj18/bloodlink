"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { useI18n } from "@/context/I18nContext";
import { Logo } from "@/components/ui";
import NotificationBell from "@/components/NotificationBell";
import LanguageSwitcher from "@/components/LanguageSwitcher";

const NAV_KEY_BY_HREF = {
  "/donor": "common.dashboard",
  "/donor/profile": "nav.profile",
  "/donor/requests": "nav.emergencyRequests",
  "/donor/responses": "nav.myResponses",
  "/donor/donations": "nav.donationHistory",
  "/donor/certificates": "nav.certificates",
  "/donor/achievements": "nav.achievements",
  "/donor/notifications": "nav.notifications",
  "/donor/settings": "nav.settings",
  "/hospital": "common.dashboard",
  "/hospital/profile": "nav.hospitalProfile",
  "/hospital/verification": "nav.verification",
  "/hospital/search": "nav.donorSearch",
  "/hospital/requests": "nav.requests",
  "/hospital/requests/new": "nav.newRequest",
  "/hospital/inventory": "nav.bloodInventory",
  "/hospital/donations": "nav.donations",
  "/hospital/notifications": "nav.notifications",
  "/hospital/settings": "nav.settings",
  "/admin": "common.dashboard",
  "/admin/hospitals": "nav.hospitals",
  "/admin/users": "nav.users",
  "/admin/requests": "nav.requests",
  "/admin/donations": "nav.donations",
  "/admin/analytics": "nav.analytics",
  "/admin/outbox": "nav.alertOutbox",
  "/admin/audit": "nav.auditLog",
  "/admin/notifications": "nav.notifications",
  "/admin/settings": "nav.settings",
};

function isActive(pathname, href) {
  if (href === "/donor" || href === "/hospital" || href === "/admin") return pathname === href;
  return pathname === href || pathname.startsWith(`${href}/`);
}

export default function Sidebar({ items }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout } = useAuth();
  const { t } = useI18n();

  function signOut() {
    logout();
    router.replace("/");
  }

  const nav = (
    <nav className="flex gap-1 lg:flex-col">
      {items.map((item) => {
        const active = isActive(pathname, item.href);
        const key = NAV_KEY_BY_HREF[item.href];
        const label = key ? t(key) : item.label;
        return (
          <Link
            key={item.href}
            href={item.href}
            className={`whitespace-nowrap rounded-xl px-3 py-2 text-sm font-medium transition ${
              active ? "bg-red-50 text-[#DC2626]" : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
            }`}
          >
            {label}
          </Link>
        );
      })}
    </nav>
  );

  return (
    <>
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-slate-200 bg-white lg:flex">
        <div className="px-5 py-5">
          <Link href="/">
            <Logo />
          </Link>
        </div>
        <div className="flex-1 overflow-y-auto px-3">{nav}</div>
        <div className="border-t border-slate-200 p-4">
          <p className="truncate text-sm font-semibold text-slate-900">{user?.name}</p>
          <p className="truncate text-xs capitalize text-slate-500">{user?.role}</p>
          <button type="button" onClick={signOut} className="mt-3 text-sm font-medium text-slate-600 hover:text-slate-900">
            {t("common.logout")}
          </button>
        </div>
      </aside>
      <div className="sticky top-0 z-30 border-b border-slate-200 bg-white lg:hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
          <Link href="/">
            <Logo />
          </Link>
          <div className="flex items-center gap-2">
            <LanguageSwitcher />
            <NotificationBell />
            <button type="button" onClick={signOut} className="text-sm font-medium text-slate-600">
              {t("common.logout")}
            </button>
          </div>
        </div>
        <div className="overflow-x-auto px-3 pb-3">{nav}</div>
      </div>
    </>
  );
}
