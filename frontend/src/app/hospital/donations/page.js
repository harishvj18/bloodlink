"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatDate } from "@/utils/constants";
import { Button, Card, ConfirmDialog, EmptyState, Field, Modal, PageSkeletons, StatusBadge, inputClass } from "@/components/ui";

export default function HospitalDonationsPage() {
  const { push } = useToast();
  const [items, setItems] = useState(null);
  const [pendingAction, setPendingAction] = useState(null);
  const [feedbackTarget, setFeedbackTarget] = useState(null);
  const [feedbackForm, setFeedbackForm] = useState({ punctuality: 5, communication: 5, comment: "" });
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api("/hospital/donations")
      .then(setItems)
      .catch((error) => push(error.message, "error"));
  }, [push]);

  useEffect(() => {
    load();
  }, [load]);

  async function confirm() {
    if (!pendingAction) return;
    setBusy(true);
    try {
      await api(`/hospital/donations/${pendingAction.id}/verify`, {
        method: "PATCH",
        body: { status: pendingAction.status },
      });
      push(`Donation marked ${pendingAction.status}`, "success");
      setPendingAction(null);
      load();
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  async function submitFeedback(event) {
    event.preventDefault();
    if (!feedbackTarget) return;
    setBusy(true);
    try {
      await api(`/hospital/donations/${feedbackTarget.id}/feedback`, {
        method: "POST",
        body: {
          punctuality: Number(feedbackForm.punctuality),
          communication: Number(feedbackForm.communication),
          comment: feedbackForm.comment.trim() || null,
        },
      });
      push("Donor feedback submitted", "success");
      setFeedbackTarget(null);
      setFeedbackForm({ punctuality: 5, communication: 5, comment: "" });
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
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Donation records & verification</h1>
        <p className="mt-1 text-sm text-slate-600">
          Review donation records at your hospital. Verifying a donation increments the donor&apos;s count and issues a PDF certificate.
        </p>
      </div>

      {items.length === 0 ? (
        <EmptyState
          title="No donation records yet"
          body="Confirm a donation from any emergency request page to record and verify it."
        />
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <Card key={item.id} className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="font-semibold text-[#0F172A]">{item.donor_name}</h2>
                    <StatusBadge value={item.verification_status} />
                    {item.is_demo ? (
                      <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-800">Demo data</span>
                    ) : null}
                  </div>
                  <p className="mt-1 text-sm text-slate-500">
                    {item.blood_group} · {item.units} unit(s) · {formatDate(item.donation_date)} · Ref {item.reference_code}
                  </p>
                  {item.certificate_number ? (
                    <p className="mt-1 text-xs font-mono text-slate-500">Certificate: {item.certificate_number}</p>
                  ) : null}
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {item.verification_status === "pending" ? (
                    <>
                      <Button variant="success" onClick={() => setPendingAction({ id: item.id, status: "verified", name: item.donor_name })}>
                        Verify
                      </Button>
                      <Button variant="secondary" onClick={() => setPendingAction({ id: item.id, status: "rejected", name: item.donor_name })}>
                        Reject
                      </Button>
                    </>
                  ) : null}
                  {item.verification_status === "verified" ? (
                    item.feedback_submitted ? (
                      <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-600">
                        Feedback submitted
                      </span>
                    ) : (
                      <Button variant="secondary" onClick={() => setFeedbackTarget(item)}>
                        Leave feedback
                      </Button>
                    )
                  ) : null}
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(pendingAction)}
        title={pendingAction?.status === "verified" ? "Verify this donation?" : "Reject this donation?"}
        body={
          pendingAction?.status === "verified"
            ? `Verifying will credit ${pendingAction?.name} and issue a digital certificate.`
            : `This marks ${pendingAction?.name}'s donation record as rejected.`
        }
        confirmLabel={pendingAction?.status === "verified" ? "Verify" : "Reject"}
        onConfirm={confirm}
        onClose={() => setPendingAction(null)}
        busy={busy}
      />

      <Modal
        open={Boolean(feedbackTarget)}
        title={`Leave feedback for ${feedbackTarget?.donor_name || "donor"}`}
        onClose={() => setFeedbackTarget(null)}
      >
        <form onSubmit={submitFeedback} className="space-y-4">
          <p className="text-xs text-slate-500">
            Feedback contributes to the donor&apos;s reliability score band. Individual comments are never shared with other hospitals.
          </p>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Punctuality (1–5)">
              <select
                className={inputClass}
                value={feedbackForm.punctuality}
                onChange={(e) => setFeedbackForm((c) => ({ ...c, punctuality: e.target.value }))}
              >
                {[5, 4, 3, 2, 1].map((v) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            </Field>
            <Field label="Communication (1–5)">
              <select
                className={inputClass}
                value={feedbackForm.communication}
                onChange={(e) => setFeedbackForm((c) => ({ ...c, communication: e.target.value }))}
              >
                {[5, 4, 3, 2, 1].map((v) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            </Field>
          </div>
          <Field label="Comment (optional)">
            <textarea
              className={inputClass}
              maxLength={500}
              value={feedbackForm.comment}
              onChange={(e) => setFeedbackForm((c) => ({ ...c, comment: e.target.value }))}
              placeholder="Prompt arrival and clear coordination."
            />
          </Field>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setFeedbackTarget(null)}>Cancel</Button>
            <Button type="submit" disabled={busy}>{busy ? "Submitting..." : "Submit feedback"}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
