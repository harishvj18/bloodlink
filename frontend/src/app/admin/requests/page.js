"use client";

import { useCallback, useEffect, useState } from "react";
import { api, withQuery } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatWhen } from "@/utils/constants";
import { Button, Card, ConfirmDialog, EmptyState, PageSkeletons, StatusBadge } from "@/components/ui";

export default function AdminRequestsPage() {
  const { push } = useToast();
  const [items, setItems] = useState(null);
  const [statusFilter, setStatusFilter] = useState("");
  const [pending, setPending] = useState(null);
  const [busy, setBusy] = useState(false);
  const [escalating, setEscalating] = useState(false);

  const load = useCallback(() => {
    api(withQuery("/admin/requests", { status: statusFilter }))
      .then(setItems)
      .catch((error) => push(error.message, "error"));
  }, [statusFilter, push]);

  useEffect(() => {
    load();
  }, [load]);

  async function runEscalationNow() {
    setEscalating(true);
    try {
      const res = await api("/admin/escalations/run?force=true", { method: "POST" });
      push(
        `Escalation check complete: ${res.escalated_count} request(s) escalated, ${res.newly_notified_donors} donor(s) notified.`,
        "success"
      );
      load();
    } catch (error) {
      push(error.message, "error");
    } finally {
      setEscalating(false);
    }
  }

  async function confirm() {
    if (!pending) return;
    setBusy(true);
    try {
      await api(`/admin/requests/${pending.id}/status`, {
        method: "PATCH",
        body: { status: pending.status, note: "Administrator action" },
      });
      push(`Request marked ${pending.status}`, "success");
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
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Emergency request monitoring</h1>
          <p className="mt-1 text-sm text-slate-600">Review all hospital requests and intervene if an emergency request is invalid or stale.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button onClick={runEscalationNow} disabled={escalating}>
            {escalating ? "Checking..." : "Run escalation check now"}
          </Button>
          {["", "open", "responses_received", "in_progress", "fulfilled", "cancelled"].map((st) => (
            <Button key={st || "all"} variant={statusFilter === st ? "navy" : "secondary"} onClick={() => setStatusFilter(st)}>
              <span className="capitalize">{st ? st.replaceAll("_", " ") : "All"}</span>
            </Button>
          ))}
        </div>
      </div>

      {items.length === 0 ? (
        <EmptyState title="No requests match" body="No emergency requests exist for this status filter." />
      ) : (
        <div className="space-y-3">
          {items.map((req) => (
            <Card key={req.id} className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="font-semibold text-[#0F172A]">{req.title}</h2>
                  <p className="mt-1 text-sm text-slate-500">
                    {req.hospital_name} · {req.blood_group} · {req.units} units · {req.city} · {req.response_count} response(s) · {formatWhen(req.created_at)}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {req.escalation_level > 0 ? (
                    <span className="rounded-full bg-red-50 px-2.5 py-1 text-xs font-semibold text-[#DC2626]">
                      Escalation L{req.escalation_level}
                    </span>
                  ) : null}
                  <StatusBadge value={req.urgency} />
                  <StatusBadge value={req.status} />
                  {req.status !== "cancelled" && req.status !== "fulfilled" ? (
                    <Button variant="secondary" onClick={() => setPending({ id: req.id, title: req.title, status: "cancelled" })}>
                      Cancel request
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
        title="Cancel emergency request?"
        body={`Cancel "${pending?.title}" and notify the hospital?`}
        confirmLabel="Cancel request"
        onConfirm={confirm}
        onClose={() => setPending(null)}
        busy={busy}
      />
    </div>
  );
}
