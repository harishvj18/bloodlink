"use client";

import Link from "next/link";
import { useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { useI18n } from "@/context/I18nContext";
import { homeForRole } from "@/utils/constants";
import LanguageSwitcher from "@/components/LanguageSwitcher";
import { Button, Logo } from "@/components/ui";

const links = [
  { href: "/about", key: "nav.about" },
  { href: "/how-it-works", key: "nav.howItWorks" },
  { href: "/availability", key: "nav.availability" },
  { href: "/qr", key: "nav.qrAccess" },
  { href: "/verify", key: "nav.verifyCert" },
];

export default function Navbar() {
  const { user, loading } = useAuth();
  const { t } = useI18n();
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
        <Link href="/" aria-label="BloodLink home">
          <Logo />
        </Link>
        <nav className="hidden items-center gap-6 text-sm font-medium text-slate-600 lg:flex">
          {links.map((link) => (
            <Link key={link.href} href={link.href} className="hover:text-slate-900">
              {t(link.key)}
            </Link>
          ))}
        </nav>
        <div className="hidden items-center gap-3 md:flex">
          <LanguageSwitcher />
          {loading ? null : user ? (
            <Link href={homeForRole(user.role)}>
              <Button>{t("common.dashboard")}</Button>
            </Link>
          ) : (
            <>
              <Link href="/login">
                <Button variant="ghost">{t("common.login")}</Button>
              </Link>
              <Link href="/register">
                <Button>{t("common.register")}</Button>
              </Link>
            </>
          )}
        </div>
        <div className="flex items-center gap-2 md:hidden">
          <LanguageSwitcher />
          <button
            type="button"
            className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700"
            onClick={() => setOpen((value) => !value)}
            aria-expanded={open}
          >
            Menu
          </button>
        </div>
      </div>
      {open ? (
        <div className="border-t border-slate-200 px-4 py-3 md:hidden">
          <div className="flex flex-col gap-2 text-sm font-medium text-slate-700">
            {links.map((link) => (
              <Link key={link.href} href={link.href} onClick={() => setOpen(false)} className="rounded-lg px-2 py-2 hover:bg-slate-50">
                {t(link.key)}
              </Link>
            ))}
            {user ? (
              <Link href={homeForRole(user.role)} onClick={() => setOpen(false)} className="rounded-lg px-2 py-2 text-[#DC2626]">
                {t("common.dashboard")}
              </Link>
            ) : (
              <>
                <Link href="/login" onClick={() => setOpen(false)} className="rounded-lg px-2 py-2">
                  {t("common.login")}
                </Link>
                <Link href="/register" onClick={() => setOpen(false)} className="rounded-lg px-2 py-2 text-[#DC2626]">
                  {t("common.register")}
                </Link>
              </>
            )}
          </div>
        </div>
      ) : null}
    </header>
  );
}
