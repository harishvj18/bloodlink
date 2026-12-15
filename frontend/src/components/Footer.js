"use client";

import Link from "next/link";
import Disclaimer from "@/components/Disclaimer";
import { useI18n } from "@/context/I18nContext";
import { Logo } from "@/components/ui";

export default function Footer() {
  const { t } = useI18n();
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-10 sm:px-6 md:flex-row md:items-start md:justify-between">
        <div>
          <Logo />
          <Disclaimer className="mt-3 max-w-sm" />
        </div>
        <div className="flex gap-10 text-sm text-slate-600">
          <div className="space-y-2">
            <p className="font-semibold text-slate-900">BloodLink</p>
            <Link href="/about" className="block hover:text-slate-900">{t("nav.about")}</Link>
            <Link href="/how-it-works" className="block hover:text-slate-900">{t("nav.howItWorks")}</Link>
            <Link href="/availability" className="block hover:text-slate-900">{t("nav.availability")}</Link>
            <Link href="/qr" className="block hover:text-slate-900">{t("nav.qrAccess")}</Link>
            <Link href="/verify" className="block hover:text-slate-900">{t("nav.verifyCert")}</Link>
          </div>
          <div className="space-y-2">
            <p className="font-semibold text-slate-900">{t("common.dashboard")}</p>
            <Link href="/register" className="block hover:text-slate-900">{t("common.register")}</Link>
            <Link href="/login" className="block hover:text-slate-900">{t("common.login")}</Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
