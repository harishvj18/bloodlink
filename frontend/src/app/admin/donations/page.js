"use client";

import { useCallback, useEffect, useState } from "react";
import { api, withQuery } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatDate } from "@/utils/constants";
import { Button, Card, ConfirmDialog, EmptyState, PageSkeletons, StatusBadge } from "@/components/ui";

export default function AdminDonationsPage() {
  const { push } = useToast();
  const [items, setItems] = useState(null);
  const [statusFilter, setStatusFilter] = useState("");
  const [pending, setPending] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api(withQuery("/admin/donations", { status: statusFilter }))
      .then(setItems)
      .catch((error) => push(error.message, "error"));
  }, [statusFilter, push]);

  useEffect(() => {
    load();
  }, [load]);

  async function confirm() {
    if (!pending) return;
    setBusy(true);
    try {
      await api(`/admin/donations/${pending.id}/verify`, {
        method: "PATCH",
        body: { status: pending.status },
      });
      push(`Donation marked ${pending.status}`, "success");
      setPending(null);
      load();
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  if (!items) return <PageSkeletons />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Donation records & verification</h1>
          <p className="mt-1 text-sm text-slate-600">
            Verify or reject donation records across hospitals. Verifying automatically issues a certificate and checks donor milestones.
          </p>
        </div>
        <div className="flex gap-2">
          {["", "pending", "verified", "rejected"].map((st) => (
            <Button key={st || "all"} variant={statusFilter === st ? "navy" : "secondary"} onClick={() => setStatusFilter(st)}>
              <span className="capitalize">{st || "All"}</span>
            </Button>
          ))}
        </div>
      </div>

      {items.length === 0 ? (
        <EmptyState title="No donation records" body="No donation records match this status filter." />
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <Card key={item.id} className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="font-semibold text-[#0F172A]">{item.donor_name}</h2>
                    <span className="text-sm text-slate-500">at {item.hospital_name}</span>
                    <StatusBadge value={item.verification_status} />
                    {item.is_demo ? (
                      <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-800">Demo data</span>
                    ) : null}
                  </div>
                  <p className="mt-1 text-sm text-slate-500">
                    {item.blood_group} · {item.units} unit(s) · {formatDate(item.donation_date)} · Ref {item.reference_code}
                  </p>
                  {item.certificate_number ? (
                    <p className="mt-1 font-mono text-xs text-slate-500">Certificate: {item.certificate_number}</p>
                  ) : null}
                </div>
                <div className="flex gap-2">
                  {item.verification_status !== "verified" ? (
                    <Button variant="success" onClick={() => setPending({ id: item.id, status: "verified", name: item.donor_name })}>
                      Verify
                    </Button>
                  ) : null}
                  {item.verification_status !== "rejected" ? (
                    <Button variant="secondary" onClick={() => setPending({ id: item.id, status: "rejected", name: item.donor_name })}>
                      Reject
                    </Button>
                  ) : null}
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(pending)}
        title={pending?.status === "verified" ? "Verify donation record?" : "Reject donation record?"}
        body={
          pending?.status === "verified"
            ? `This verifies ${pending?.name}'s donation, updates verified count, unlocks milestones and issues a PDF certificate.`
            : `This marks ${pending?.name}'s record as rejected.`
        }
        confirmLabel={pending?.status === "verified" ? "Verify" : "Reject"}
        onConfirm={confirm}
        onClose={() => setPending(null)}
        busy={busy}
      />
    </div>
  );
}
