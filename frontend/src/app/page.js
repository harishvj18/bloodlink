"use client";

import Link from "next/link";
import Footer from "@/components/Footer";
import Navbar from "@/components/Navbar";
import Disclaimer from "@/components/Disclaimer";
import PublicStatsBar from "@/components/PublicStatsBar";
import { useI18n } from "@/context/I18nContext";
import { Button } from "@/components/ui";

const steps = [
  {
    number: "01",
    title: "Donors set availability",
    body: "A donor adds a blood group, city, area and whether they are available to be contacted for coordination.",
  },
  {
    number: "02",
    title: "Hospitals get verified",
    body: "A hospital submits its license details. An administrator approves the account before search or requests open.",
  },
  {
    number: "03",
    title: "Requests, tracking & certificates",
    body: "Verified hospitals post urgent needs, track donor responses, confirm verified donations and issue PDF certificates.",
  },
];

const features = [
  {
    title: "Privacy-first donor discovery",
    body: "Verified hospitals filter by blood group, city, area, availability and distance without exposing phone numbers or addresses.",
  },
  {
    title: "QR emergency access",
    body: "Shareable QR codes link directly to BloodLink's emergency coordination portal without embedding private donor data.",
  },
  {
    title: "Verified donation certificates",
    body: "Every verified donation unlocks a downloadable PDF certificate with a scannable public verification code.",
  },
  {
    title: "Milestones & notifications",
    body: "Donors track verified donations, unlock safe milestone badges and receive instant alerts for matching requests.",
  },
];

export default function HomePage() {
  const { t } = useI18n();

  return (
    <div className="min-h-screen bg-white">
      <Navbar />
      <main>
        <section className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:py-24">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.16em] text-[#DC2626]">{t("home.eyebrow")}</p>
            <h1 className="mt-4 text-4xl font-semibold tracking-tight text-[#0F172A] sm:text-5xl sm:leading-[1.1]">
              {t("home.headline")}
            </h1>
            <p className="mt-5 max-w-xl text-base leading-7 text-slate-600">
              {t("home.subtitle")}
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link href="/register">
                <Button className="w-full sm:w-auto">{t("home.ctaDonor")}</Button>
              </Link>
              <Link href="/hospital/search">
                <Button variant="navy" className="w-full sm:w-auto">{t("home.ctaHospital")}</Button>
              </Link>
              <Link href="/qr">
                <Button variant="secondary" className="w-full sm:w-auto">{t("home.ctaQr")}</Button>
              </Link>
            </div>
            <Disclaimer className="mt-6 max-w-xl" />
          </div>
          <div className="rounded-3xl border border-slate-200 bg-slate-50 p-4 shadow-card">
            <div className="rounded-2xl bg-white p-5">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">Product preview</p>
                <span className="rounded-full bg-red-50 px-2.5 py-1 text-xs font-semibold text-[#DC2626]">{t("common.critical")}</span>
              </div>
              <h2 className="mt-4 text-lg font-semibold text-[#0F172A]">O+ coordination request</h2>
              <p className="mt-2 text-sm leading-6 text-slate-500">
                Illustrative card only. BloodLink shows matching donors and collects accept or decline responses. It does not judge compatibility or guarantee availability.
              </p>
              <div className="mt-5 grid grid-cols-3 gap-3 text-sm">
                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">Group</p>
                  <p className="mt-1 font-semibold">O+</p>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">City</p>
                  <p className="mt-1 font-semibold">Mumbai</p>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">Units</p>
                  <p className="mt-1 font-semibold">3</p>
                </div>
              </div>
            </div>
          </div>
        </section>

        <PublicStatsBar />

        <section id="how" className="border-t border-slate-200 bg-[#F8FAFC]">
          <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <h2 className="text-2xl font-semibold tracking-tight text-[#0F172A]">{t("home.howTitle")}</h2>
                <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
                  {t("home.howSubtitle")}
                </p>
              </div>
              <Link href="/how-it-works" className="text-sm font-semibold text-[#DC2626] hover:underline">
                {t("nav.howItWorks")}
              </Link>
            </div>
            <div className="mt-8 grid gap-4 md:grid-cols-3">
              {steps.map((step) => (
                <article key={step.number} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-card">
                  <p className="text-sm font-semibold text-[#DC2626]">{step.number}</p>
                  <h3 className="mt-3 text-lg font-semibold text-[#0F172A]">{step.title}</h3>
                  <p className="mt-2 text-sm leading-6 text-slate-600">{step.body}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section id="benefits" className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <h2 className="text-2xl font-semibold tracking-tight text-[#0F172A]">{t("home.capabilitiesTitle")}</h2>
          <div className="mt-8 grid gap-4 md:grid-cols-2">
            {features.map((item) => (
              <article key={item.title} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-card">
                <h3 className="text-lg font-semibold text-[#0F172A]">{item.title}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-600">{item.body}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="border-t border-slate-200 bg-[#F8FAFC]">
          <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-6 px-4 py-14 sm:px-6 md:flex-row md:items-center">
            <div>
              <p className="text-sm font-semibold uppercase tracking-wide text-[#DC2626]">{t("home.qrBannerEyebrow")}</p>
              <h2 className="mt-2 text-2xl font-semibold tracking-tight text-[#0F172A]">
                {t("home.qrBannerTitle")}
              </h2>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
                {t("home.qrBannerBody")}
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link href="/qr"><Button>{t("home.openQr")}</Button></Link>
              <Link href="/verify"><Button variant="secondary">{t("home.verifyBtn")}</Button></Link>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
