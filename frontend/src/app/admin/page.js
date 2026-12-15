"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useI18n } from "@/context/I18nContext";
import { useToast } from "@/context/ToastContext";
import { formatWhen } from "@/utils/constants";
import { Button, Card, ConfirmDialog, EmptyState, PageSkeletons, StatusBadge } from "@/components/ui";

const labels = [
  ["donors", "Total donors"],
  ["hospitals", "Total hospitals"],
  ["verified_hospitals", "Verified hospitals"],
  ["pending_hospitals", "Pending hospitals"],
  ["active_requests", "Active requests"],
  ["fulfilled_requests", "Completed requests"],
  ["verified_donations", "Verified donations"],
  ["certificates_issued", "Certificates issued"],
];

export default function AdminDashboard() {
  const { t } = useI18n();
  const { push } = useToast();
  const [stats, setStats] = useState(null);
  const [hospitals, setHospitals] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(null);
  const [busy, setBusy] = useState(false);
  const [escalating, setEscalating] = useState(false);

  function load() {
    return Promise.all([api("/admin/stats"), api("/admin/hospitals"), api("/admin/analytics")]).then(
      ([nextStats, nextHospitals, nextAnalytics]) => {
        setStats(nextStats);
        setHospitals(nextHospitals);
        setAnalytics(nextAnalytics);
      }
    );
  }

  async function runEscalationNow() {
    setEscalating(true);
    try {
      const res = await api("/admin/escalations/run?force=true", { method: "POST" });
      push(
        `Escalation check: ${res.escalated_count} request(s) escalated, ${res.newly_notified_donors} donor(s) notified.`,
        "success"
      );
      await load();
    } catch (error) {
      push(error.message, "error");
    } finally {
      setEscalating(false);
    }
  }

  useEffect(() => {
    load()
      .catch((error) => push(error.message, "error"))
      .finally(() => setLoading(false));
  }, [push]);

  async function confirm() {
    if (!pending) return;
    setBusy(true);
    try {
      const updated = await api(`/admin/hospitals/${pending.id}/verify`, {
        method: "PATCH",
        body: { action: pending.action },
      });
      setHospitals((current) => current.map((item) => (item.id === updated.id ? updated : item)));
      const nextStats = await api("/admin/stats");
      setStats(nextStats);
      push(pending.action === "approve" ? "Hospital approved" : "Hospital rejected", "success");
      setPending(null);
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <PageSkeletons />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">{t("adminDash.title")}</h1>
          <p className="mt-1 text-sm text-slate-600">{t("adminDash.subtitle")}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={runEscalationNow} disabled={escalating}>
            {escalating ? t("common.loading") : t("adminDash.runEscalation")}
          </Button>
          <Link href="/admin/donations"><Button variant="secondary">{t("adminDash.reviewDonations")} ({stats?.pending_donations || 0})</Button></Link>
          <Link href="/admin/analytics"><Button>{t("nav.analytics")}</Button></Link>
        </div>
      </div>

      {stats ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {labels.map(([key, label]) => (
            <Card key={key} className="p-5">
              <p className="text-sm text-slate-500">{label}</p>
              <p className="mt-2 text-3xl font-semibold text-[#0F172A]">{stats[key]}</p>
            </Card>
          ))}
        </div>
      ) : null}

      <Card className="overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
          <h2 className="text-lg font-semibold text-[#0F172A]">{t("adminDash.hospitalVerification")}</h2>
          <Link href="/admin/hospitals" className="text-sm font-semibold text-[#DC2626]">{t("common.viewAll")}</Link>
        </div>
        {hospitals.length === 0 ? (
          <div className="p-5">
            <EmptyState title="No hospitals" body="Hospital registrations will appear here for approval." />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">Hospital</th>
                  <th className="px-4 py-3 font-medium">City</th>
                  <th className="px-4 py-3 font-medium">License</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Actions</th>
                </tr>
              </thead>
              <tbody>
                {hospitals.slice(0, 6).map((hospital) => (
                  <tr key={hospital.id} className="border-t border-slate-100">
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-900">{hospital.hospital_name}</p>
                      <p className="text-xs text-slate-500">{hospital.email}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{hospital.city}</td>
                    <td className="px-4 py-3 text-slate-600">{hospital.license_no}</td>
                    <td className="px-4 py-3">
                      <StatusBadge value={hospital.verification_status} />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2">
                        <Button
                          variant="success"
                          className="px-3 py-1.5"
                          disabled={hospital.verification_status === "verified"}
                          onClick={() => setPending({ id: hospital.id, action: "approve", name: hospital.hospital_name })}
                        >
                          Approve
                        </Button>
                        <Button
                          variant="secondary"
                          className="px-3 py-1.5"
                          disabled={hospital.verification_status === "rejected"}
                          onClick={() => setPending({ id: hospital.id, action: "reject", name: hospital.hospital_name })}
                        >
                          Reject
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Card className="p-5">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-[#0F172A]">{t("adminDash.recentActivity")}</h2>
          <Link href="/admin/requests" className="text-sm font-semibold text-[#DC2626]">{t("adminDash.monitorRequests")}</Link>
        </div>
        {!analytics?.recent_activity?.length ? (
          <p className="mt-3 text-sm text-slate-500">No recent request activity recorded.</p>
        ) : (
          <ul className="mt-3 divide-y divide-slate-100 text-sm">
            {analytics.recent_activity.slice(0, 6).map((item) => (
              <li key={item.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <span className="text-slate-700">{item.description}</span>
                <span className="text-xs text-slate-400">{formatWhen(item.created_at)}</span>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <ConfirmDialog
        open={Boolean(pending)}
        title={pending?.action === "approve" ? "Approve hospital?" : "Reject hospital?"}
        body={`${pending?.name || "This hospital"} will ${pending?.action === "approve" ? "be able to search donors and post requests" : "lose access to search and new requests"}.`}
        confirmLabel={pending?.action === "approve" ? "Approve" : "Reject"}
        onConfirm={confirm}
        onClose={() => setPending(null)}
        busy={busy}
      />
    </div>
  );
}
