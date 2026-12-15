"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { Button, Card, ConfirmDialog, EmptyState, PageSkeletons, StatusBadge } from "@/components/ui";

export default function AdminHospitalsPage() {
  const { push } = useToast();
  const [hospitals, setHospitals] = useState(null);
  const [filter, setFilter] = useState("all");
  const [pending, setPending] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api("/admin/hospitals")
      .then(setHospitals)
      .catch((error) => push(error.message, "error"));
  }, [push]);

  useEffect(() => {
    load();
  }, [load]);

  async function confirm() {
    if (!pending) return;
    setBusy(true);
    try {
      await api(`/admin/hospitals/${pending.id}/verify`, {
        method: "PATCH",
        body: { action: pending.action },
      });
      push(pending.action === "approve" ? "Hospital approved" : "Hospital rejected", "success");
      setPending(null);
      load();
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  if (!hospitals) return <PageSkeletons />;

  const filtered = filter === "all" ? hospitals : hospitals.filter((h) => h.verification_status === filter);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Hospitals & verification</h1>
          <p className="mt-1 text-sm text-slate-600">Approve or reject hospital license submissions.</p>
        </div>
        <div className="flex gap-2">
          {["all", "pending", "verified", "rejected"].map((status) => (
            <Button key={status} variant={filter === status ? "navy" : "secondary"} onClick={() => setFilter(status)}>
              <span className="capitalize">{status}</span>
            </Button>
          ))}
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState title="No hospitals match" body="Try a different verification filter." />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">Hospital</th>
                  <th className="px-4 py-3 font-medium">Contact person</th>
                  <th className="px-4 py-3 font-medium">City / Address</th>
                  <th className="px-4 py-3 font-medium">License</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((h) => (
                  <tr key={h.id} className="border-t border-slate-100">
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-900">{h.hospital_name}</p>
                      <p className="text-xs text-slate-500">{h.email} · {h.phone}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{h.contact_person}</td>
                    <td className="px-4 py-3 text-slate-600">
                      <p>{h.city}</p>
                      <p className="text-xs text-slate-400">{h.address}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{h.license_no}</td>
                    <td className="px-4 py-3"><StatusBadge value={h.verification_status} /></td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2">
                        <Button
                          variant="success"
                          className="px-3 py-1.5"
                          disabled={h.verification_status === "verified"}
                          onClick={() => setPending({ id: h.id, action: "approve", name: h.hospital_name })}
                        >
                          Approve
                        </Button>
                        <Button
                          variant="secondary"
                          className="px-3 py-1.5"
                          disabled={h.verification_status === "rejected"}
                          onClick={() => setPending({ id: h.id, action: "reject", name: h.hospital_name })}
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
        </Card>
      )}

      <ConfirmDialog
        open={Boolean(pending)}
        title={pending?.action === "approve" ? "Approve hospital?" : "Reject hospital?"}
        body={`${pending?.name || "This hospital"} will ${pending?.action === "approve" ? "gain access to donor search and emergency requests" : "be blocked from hospital actions"}.`}
        confirmLabel={pending?.action === "approve" ? "Approve" : "Reject"}
        onConfirm={confirm}
        onClose={() => setPending(null)}
        busy={busy}
      />
    </div>
  );
}
