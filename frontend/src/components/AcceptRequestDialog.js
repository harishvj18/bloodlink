"use client";

import { Button } from "@/components/ui";

export default function AcceptRequestDialog({
  open,
  hospitalName,
  onAcceptAndShare,
  onAcceptOnly,
  onClose,
  busy,
}) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[60] flex items-end justify-center bg-slate-900/40 p-4 sm:items-center">
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl" role="dialog" aria-modal="true">
        <h3 className="text-lg font-semibold text-[#0F172A]">Accept request &amp; live location</h3>
        <p className="mt-2 text-sm leading-6 text-slate-600">
          Accepting will share your live location with <strong>{hospitalName || "the hospital"}</strong> until the
          request is fulfilled, cancelled, or you stop sharing. You can stop anytime.
        </p>
        <p className="mt-2 text-xs leading-5 text-slate-500">
          This records your coordination response. Medical eligibility is verified by healthcare staff.
        </p>
        <div className="mt-6 flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:justify-end">
          <Button variant="ghost" onClick={onClose} disabled={busy}>
            Cancel
          </Button>
          <Button variant="secondary" onClick={onAcceptOnly} disabled={busy}>
            Accept without sharing
          </Button>
          <Button variant="success" onClick={onAcceptAndShare} disabled={busy}>
            {busy ? "Working..." : "Accept and share location"}
          </Button>
        </div>
      </div>
    </div>
  );
}
