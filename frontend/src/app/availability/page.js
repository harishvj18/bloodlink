"use client";

import { useCallback, useEffect, useState } from "react";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
import { api, withQuery } from "@/services/api";
import { BLOOD_GROUPS, formatRelativeTime } from "@/utils/constants";
import { Card, EmptyState, PageSkeletons, StatusBadge, inputClass } from "@/components/ui";

export default function PublicAvailabilityPage() {
  const [data, setData] = useState(null);
  const [city, setCity] = useState("");
  const [bloodGroup, setBloodGroup] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    setLoading(true);
    api(withQuery("/public/availability", { city, blood_group: bloodGroup }), { auth: false })
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [city, bloodGroup]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <main className="mx-auto max-w-6xl space-y-6 px-4 py-12 sm:px-6">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wider text-[#DC2626]">Blood bank status</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-[#0F172A]">Public blood availability</h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
            Non-numeric stock status reported by verified hospitals across cities.
          </p>
        </div>

        <div className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm font-medium text-amber-950">
          Availability may change. Confirm with the hospital.
        </div>

        <Card className="p-4">
          <div className="grid gap-3 sm:grid-cols-2 md:max-w-lg">
            <select className={inputClass} value={city} onChange={(e) => setCity(e.target.value)}>
              <option value="">All cities</option>
              {(data?.cities || []).map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
            <select className={inputClass} value={bloodGroup} onChange={(e) => setBloodGroup(e.target.value)}>
              <option value="">All blood groups</option>
              {BLOOD_GROUPS.map((bg) => (
                <option key={bg} value={bg}>{bg}</option>
              ))}
            </select>
          </div>
        </Card>

        {loading || !data ? (
          <PageSkeletons />
        ) : data.summary.length === 0 ? (
          <EmptyState
            title="No blood stock reported"
            body="Verified hospitals have not published inventory matching these filters yet."
          />
        ) : (
          <div className="space-y-6">
            <Card className="p-6">
              <h2 className="text-lg font-semibold text-[#0F172A]">Status by city & blood group</h2>
              <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {data.summary.map((item) => (
                  <div
                    key={`${item.city}-${item.blood_group}`}
                    className="rounded-xl border border-slate-200 bg-slate-50/50 p-4"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xl font-semibold text-[#DC2626]">{item.blood_group}</span>
                      <StatusBadge value={item.status} />
                    </div>
                    <p className="mt-2 text-sm font-medium text-[#0F172A]">{item.city}</p>
                    <p className="mt-1 text-xs text-slate-500">
                      {item.hospital_count} verified hospital{item.hospital_count === 1 ? "" : "s"} · updated{" "}
                      {formatRelativeTime(item.updated_at)}
                    </p>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="overflow-hidden">
              <div className="border-b border-slate-100 px-5 py-4">
                <h2 className="text-lg font-semibold text-[#0F172A]">Verified hospital breakdown</h2>
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="px-4 py-3 font-medium">Hospital</th>
                      <th className="px-4 py-3 font-medium">City</th>
                      <th className="px-4 py-3 font-medium">Blood group</th>
                      <th className="px-4 py-3 font-medium">Status</th>
                      <th className="px-4 py-3 font-medium">Last updated</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.hospitals.map((row, idx) => (
                      <tr key={`${row.hospital_name}-${row.blood_group}-${idx}`} className="border-t border-slate-100">
                        <td className="px-4 py-3 font-medium text-[#0F172A]">{row.hospital_name}</td>
                        <td className="px-4 py-3 text-slate-600">{row.city}</td>
                        <td className="px-4 py-3 font-semibold text-[#DC2626]">{row.blood_group}</td>
                        <td className="px-4 py-3"><StatusBadge value={row.status} /></td>
                        <td className="px-4 py-3 text-xs text-slate-500">{formatRelativeTime(row.updated_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        )}
      </main>
      <Footer />
    </div>
  );
}
