"use client";

import { useEffect, useState } from "react";
import { api } from "@/services/api";

export default function PublicStatsBar() {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    api("/public/stats", { auth: false })
      .then(setStats)
      .catch(() => {});
  }, []);

  if (!stats) return null;

  const cards = [
    ["Registered donors", stats.donors],
    ["Verified hospitals", stats.verified_hospitals],
    ["Active requests", stats.active_requests],
    ["Verified donations", stats.verified_donations],
  ];

  return (
    <section className="border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-semibold text-[#0F172A]">Live platform overview</h2>
          {stats.includes_demo_data ? (
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">
              Database counts (includes seeded demo records)
            </span>
          ) : (
            <span className="rounded-full bg-green-50 px-3 py-1 text-xs font-medium text-green-700">
              Live database counts
            </span>
          )}
        </div>
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {cards.map(([label, value]) => (
            <div key={label} className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-5">
              <p className="text-sm text-slate-500">{label}</p>
              <p className="mt-2 text-3xl font-semibold text-[#0F172A]">{value}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
